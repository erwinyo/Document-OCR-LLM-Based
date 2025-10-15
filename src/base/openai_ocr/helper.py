def do_orientation_correction(
    base64_image, prompt, model, model_name, reasoning, text
) -> int:
    """
    Perform orientation correction on the image.
    """
    response = model.responses.create(
        model=model_name,
        input=[
            {
                "role": "system",
                "content": "You are a vision assistant model that capable to understand photo orientation of a document.",
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        "text": prompt,
                    },
                    {
                        "type": "input_image",
                        "image_url": f"data:image/jpeg;base64,{base64_image}",
                        "detail": "high",
                    },
                ],
            },
        ],
        reasoning=reasoning,
        text=text,
    )

    response = int(response.output_text)
    return response

def do_categorize_diploma_certificate(
    base64_image, prompt, model, model_name, reasoning, text
) -> int:
    """
    Do categorization diploma certification.
    """
    response = model.responses.create(
        model=model_name,
        input=[
            {
                "role": "system",
                "content": "You are a vision assistant model that capable to understand diploma certificate document.",
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        "text": prompt,
                    },
                    {
                        "type": "input_image",
                        "image_url": f"data:image/jpeg;base64,{base64_image}",
                        "detail": "high",
                    },
                ],
            },
        ],
        reasoning=reasoning,
        text=text,
    )

    response = response.output_text
    return response

def do_ocr(base64_image, prompt, schema, model, model_name, reasoning, text):
    verbosity = text.get("verbosity", "low")
    response = model.responses.create(
        model=model_name,
        input=[
            {
                "role": "system",
                "content": "You are a vision assistant model that capable to do OCR (Optical Character Recognition) on the given image accurately and capable to parse complex image document.",
            },
            {
                "role": "user",
                "content": [
                    {"type": "input_text", "text": prompt},
                    {
                        "type": "input_image",
                        "image_url": f"data:image/jpeg;base64,{base64_image}",
                        "detail": "high",
                    },
                ],
            },
        ],
        reasoning=reasoning,
        text={
            "format": {
                "type": "json_schema",
                "name": "document_ocr",
                "schema": schema,
                "strict": True,
            },
            "verbosity": verbosity,
        },
    )

    return response