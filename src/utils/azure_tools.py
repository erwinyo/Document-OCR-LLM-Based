# Built-in imports
import re
import os
import io
import json
import uuid
from datetime import datetime
from contextlib import contextmanager
from typing import Any, Dict, List, Optional, Sequence

# Third-party imports
import cv2
from azure.core.credentials import AzureKeyCredential
from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.ai.documentintelligence.models import AnalyzeOutputOption, AnalyzeResult

# Local imports
from base.config import logger

endpoint = os.getenv("DOCUMENTINTELLIGENCE_ENDPOINT")
key = os.getenv("DOCUMENTINTELLIGENCE_API_KEY")
document_intelligence_client = DocumentIntelligenceClient(
    endpoint=endpoint, credential=AzureKeyCredential(key)
)


def azure_document_intelligence_client(file_path_or_numpy) -> dict:
    if isinstance(file_path_or_numpy, str):
        with open(file_path_or_numpy, "rb") as f:
            poller = document_intelligence_client.begin_analyze_document(
                "prebuilt-read",
                body=f,
            )
    else:
        _, img_encoded = cv2.imencode(".jpg", file_path_or_numpy)
        image_bytes = io.BytesIO(img_encoded.tobytes())
        poller = document_intelligence_client.begin_analyze_document(
            "prebuilt-read", body=image_bytes
        )

    result: AnalyzeResult = poller.result()
    operation_id = poller.details["operation_id"]
    logger.debug(f"Azure Document Intelligence Result: {result}")
    return result


def extract_angle_from_azure_result(result_of_one_page: dict) -> int:
    """
    Extracts the angle from the Azure Document Intelligence result.
    The angle is rounded to the closest 0, 90, 180, or -90 degrees.
    If the angle is -90, it is converted to 270 degrees.
    """
    angle = result_of_one_page.get("angle", 0)
    logger.debug(f"Original extracted angle: {angle} degrees")

    # Round angle to the closest 0, 90, 180, or -90
    angle = min([0, 90, 180, -90], key=lambda x: abs(x - angle))
    if angle == -90:
        angle = 270

    logger.debug(f"Extracted angle after rounding: {angle} degrees")
    return angle


def extract_texts_and_from_azure_result(result_of_one_page: dict):
    words = result_of_one_page.get("words", [])

    result_words_content = []
    result_words_coordinates = []
    for word in words:
        content: str = word["content"]
        polygon: list = word.get("polygon", [])
        result_words_content.append(content)
        result_words_coordinates.append(polygon)

    return (result_words_content, result_words_coordinates)


def extract_paragraphs_from_azure_result(paragraphs: list):
    result_paragraphs_content = []
    result_paragraphs_coordinates = []
    for paragraph in paragraphs:
        content: str = paragraph["content"]
        polygon: list = paragraph.get("polygon", [])
        result_paragraphs_content.append(content)
        result_paragraphs_coordinates.append(polygon)

    return (result_paragraphs_content, result_paragraphs_coordinates)


def get_vertical_bounds(y_coords):
    """
    Compute the vertical (top and bottom) Y bounds of the bounding box
    from its 4 Y coordinates: y1 (top-left), y2 (top-right),
    y3 (bottom-right), y4 (bottom-left)
    """
    top_y = (y_coords[0] + y_coords[1]) / 2
    bottom_y = (y_coords[2] + y_coords[3]) / 2
    return top_y, bottom_y


def boxes_horizontally_aligned(box1, box2, tolerance=15):
    """
    Returns True if two bounding boxes are horizontally aligned (i.e., on the same line)
    based on their vertical bounds and a pixel tolerance.
    """
    top1, bottom1 = get_vertical_bounds(box1)
    top2, bottom2 = get_vertical_bounds(box2)
    # Check if the vertical centers are close enough
    return abs(top1 - top2) <= tolerance or abs(bottom1 - bottom2) <= tolerance


def extract_paragraphs_with_horizontal_selection(
    paragraphs_of_one_page: list, tolerance=15
) -> list:
    """
    Merge texts whose bounding boxes are horizontally aligned into single strings.
    Returns a list of merged strings.
    """

    paragraphs = []
    y_axis = []
    for paragraph in paragraphs_of_one_page:
        content = paragraph.get("content")
        polygon = paragraph.get("boundingRegions")[0].get("polygon", [])
        paragraphs.append(content)
        y_axis.append(
            [polygon[i] for i in [1, 3, 5, 7]]
        )  # Extract Y coordinates from polygon

    logger.debug(f"Extracted paragraphs: {paragraphs}")
    logger.debug(f"Extracted Y axis coordinates: {y_axis}")

    already = set()
    final_texts = []
    n = len(paragraphs)
    for idx_parent in range(n):
        if idx_parent in already:
            continue
        texts = paragraphs[idx_parent]
        for idx_child in range(n):
            if idx_child == idx_parent or idx_child in already:
                continue
            if boxes_horizontally_aligned(
                y_axis[idx_parent], y_axis[idx_child], tolerance
            ):
                texts += f" {paragraphs[idx_child]}"
                already.add(idx_child)
        final_texts.append(texts)
        already.add(idx_parent)

    length = len(final_texts)
    final_texts = "\n".join(final_texts)

    return final_texts, length


def filter_artifacts(strings):
    # 1) Numbers + dashes, e.g. "7 - - ", "10 - - - - "
    re_num_dash = re.compile(r"^\d+(?:\s*-\s*)+$")

    # 2) A single word (letters, digits or underscore), optionally prefixed by a dot:
    #    e.g. ". I ", "Foo", ".bar", "X123"
    re_single_word = re.compile(r"^[.]?\s*\w+\s*$")

    filtered = []
    for s in strings:
        if re_num_dash.match(s) or re_single_word.match(s):
            # this is an artifact → skip
            continue
        filtered.append(s)
    return filtered


def group_by_horizontal_alignment(rects, tol=5):
    """
    Cluster rectangles into horizontal groups.

    rects: list of [x1,y1, x2,y2, x3,y3, x4,y4]
    tol:   maximum y‐difference (in pixels) to consider two strips part of the same row

    Returns a list of groups, each group is a list of rects.
    """
    # Compute each rect's top‐edge y (average of the two top corners)
    tops = [((r[1] + r[3]) / 2.0, i) for i, r in enumerate(rects)]

    # Sort by y ascending
    tops.sort(key=lambda yi: yi[0])

    if len(tops) == 0:
        return []

    groups = []
    current_group = [tops[0]]

    # Sweep through sorted y's, grouping when close
    for y, idx in tops[1:]:
        prev_y, _ = current_group[-1]
        if abs(y - prev_y) <= tol:
            current_group.append((y, idx))
        else:
            groups.append(current_group)
            current_group = [(y, idx)]
    groups.append(current_group)

    # Convert groups of (y,idx) into groups of rects
    rect_groups = [[rects[idx] for (_, idx) in grp] for grp in groups]
    return rect_groups


def extract_texts_and_from_azure_result_with_index_at_end(page: dict):
    contents, coords = [], []
    for i, word in enumerate(page.get("words", [])):

        polygon = word.get("polygon", []).copy()
        polygon.append(i)

        contents.append(word["content"])
        coords.append(polygon)

    return contents, coords


def extract_words_with_horizontal_selection_v2(
    raw_result_from_azure: dict, tolerance=15
) -> list:
    result = raw_result_from_azure
    page = result.pages[0]

    word_contents, word_coordinates = (
        extract_texts_and_from_azure_result_with_index_at_end(page)
    )
    # Do horizontal selection
    texts = []
    groups = group_by_horizontal_alignment(word_coordinates, tol=tolerance)
    for gi, group in enumerate(groups):
        text = ""

        sorted_group = sorted(group, key=lambda rect: rect[0])
        for r in sorted_group:
            idx = r[-1]
            # print(r)
            text += f"{word_contents[idx]} "
        texts.append(text.strip())

    texts = filter_artifacts(texts)

    length = len(texts)
    texts = "\n".join(texts)
    return texts, length
