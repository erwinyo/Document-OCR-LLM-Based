from base.config import DOCUMENT_TITLE_CONFIG

def document_title_validation(valdiation: dict, document_type: str):
    errors = []
    for key, value in valdiation.items():
        if key == "title" and value is None:
            errors.append(f"INVALID: {key} is None.")
        elif key == "title" and value.lower() not in [
            t.lower() for t in DOCUMENT_TITLE_CONFIG[document_type]
        ]:
            errors.append(
                f"INVALID: {key} is {value}, expected one of: {', '.join(DOCUMENT_TITLE_CONFIG[document_type])}."
            )

    return errors


def document_title_validation_reason_message(valdiation: dict, document_type: str):
    errors = []
    for key, value in valdiation.items():
        if key == "title" and value is None:
            errors.append(f"Invalid: Document title is not found.")
        elif key == "title" and value.lower() not in [
            t.lower() for t in DOCUMENT_TITLE_CONFIG[document_type]
        ]:
            errors.append(f"Invalid: Document title is incorrect.")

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
