MIN_CONTENT_LENGTH = 300

def clean_text(text: str) -> str:
    """Remove unnecessary whitespace."""

    return " ".join(text.split())


def is_valid_content(text: str) -> bool:
    """Check whether extracted content is usable."""

    if not text or len(text) < MIN_CONTENT_LENGTH:
        return False

    error_messages = [
        "please enable javascript",
        "access denied",
        "verify you are human",
        "checking your browser",
        "enable javascript to continue"
    ]

    return not any(
        message in text.lower()
        for message in error_messages
    )
