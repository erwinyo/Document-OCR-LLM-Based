from base.config import (
    logger,
    DOCUMENT_TITLE_CONFIG,
    DOCUMENT_DIGIT_CONFIG,
    ALPHABET_TO_NUMERIC_DICT,
)


def postprocessing_total_confidence(ocr_result):
    ret = 0

    if ocr_result is None or len(ocr_result) == 0:
        return ret

    for i, ocr in enumerate(ocr_result):
        if (
            "provinsi" in ocr[1][0].lower()
            or "provlnsi" in ocr[1][0].lower()
            or "provinsl" in ocr[1][0].lower()
            or "provlnsl" in ocr[1][0].lower()
        ):
            ret += (100 - i) * 100

        if "nik" in ocr[1][0].lower() or "nlk" in ocr[1][0].lower():
            ret += (100 - i) * 100

    return ret


def convert_alphabet_to_numeric(reading, flag=False):
    """
    Convert specific alphabetic characters in a string to numeric characters.

    Args:
        reading (str): The input string.

    Returns:
        str: The converted string with alphabetic characters replaced by numeric characters.
    """
    if reading is None or not isinstance(reading, str):
        return reading

    for char, num in ALPHABET_TO_NUMERIC_DICT.items():
        reading = reading.replace(char, num)

    if flag == True:
        if "/" in reading:
            reading = reading.split("/")[0]

    return reading


def sum_all_numeric_characters(reading):
    """
    Sum all numeric characters in a string.

    Args:
        reading (str): The input string.

    Returns:
        int: The sum of all numeric characters.
    """
    if reading is None or not isinstance(reading, str):
        return reading

    return sum(int(char) for char in reading if char.isdigit())


def validate_numeric_id(reading, key):
    """
    Validate if the reading is all numeric characters and has the desired length.

    Args:
        reading (str): The input string to validate.
        desired_length (int): The desired length of the numeric string.

    Returns:
        bool: True if the reading is numeric and matches the desired length, False otherwise.
    """
    if reading is None or not isinstance(reading, str):
        return False, "is invalid"
        # return False, "is invalid"

    # # Check if the reading is all numeric characters
    if not reading.isdigit():
        return False, "is not numeric"
        # return False, "is invalid"

    desired_length = DOCUMENT_DIGIT_CONFIG.get(key, 0)
    if desired_length == 0:
        return False, "is not a valid key"
        # return False, "is invalid"

    # Check if the length of the reading matches the desired length
    if len(reading) != desired_length:
        return False, "length is incorrect"
        # return False, "is invalid"

    return True, None


def convert_empty_string_to_none(data):
    """
    Recursively traverse a dictionary and convert any string value "null" to Python None.

    Args:
        data: A dictionary, list, or primitive value to process

    Returns:
        The processed data structure with "null" strings converted to None
    """
    if isinstance(data, dict):
        return {key: convert_empty_string_to_none(value) for key, value in data.items()}
    elif isinstance(data, list):
        return [convert_empty_string_to_none(item) for item in data]
    elif data == "null" or data == "":
        return None
    else:
        return data


def strip_symbols(reading):
    """
    Strip symbols from a string.

    Args:
        text (str): The input string.

    Returns:
        str: The string with symbols stripped.
    """
    if reading is None or not isinstance(reading, str):
        return reading

    return "".join(char for char in reading if char.isalnum() or char.isspace())


def strip_whitespace(reading):
    """
    Strip leading and trailing whitespace from a string.

    Args:
        text (str): The input string.

    Returns:
        str: The string with leading and trailing whitespace stripped.
    """
    if reading is None or not isinstance(reading, str):
        return reading

    reading = reading.replace(" ", "")

    return reading.strip()


def general_document_validation(valdiation: dict):
    errors = []
    for key, value in valdiation.items():
        if value is None:
            errors.append(f"INVALID: {key} is None.")
        elif isinstance(value, str) and (value == "" or value == "null"):
            errors.append(f"INVALID: {key} is empty.")
        elif isinstance(value, bool) and not value:
            errors.append(f"INVALID: {key} is False.")

    return errors


def convert_snake_case_to_camel_case_with_space(snake_str):
    """
    Convert a snake_case string to CamelCase with spaces.

    Args:
        snake_str (str): The input snake_case string.

    Returns:
        str: The converted CamelCase string with spaces.
    """
    components = snake_str.split("_")
    return " ".join(x.title() for x in components)


def general_document_validation_reason_message(valdiation: dict):
    reason_messages = []
    flag = False
    reason_message = ""
    for key, value in valdiation.items():
        if (
            value is None
            or (isinstance(value, str) and (value == "" or value == "null"))
            or (isinstance(value, bool) and not value)
        ):
            flag = True
            if reason_message == "":
                reason_message = f"{convert_snake_case_to_camel_case_with_space(key)}"
            else:
                reason_message += (
                    f", {convert_snake_case_to_camel_case_with_space(key)}"
                )

    if flag:
        reason_messages.append(f"Invalid: {reason_message}.")
        return reason_messages

    return reason_messages
