import re

FORBIDDEN_CHARS = r'[<>:"/\\|?*\x00-\x1f]'


def sanitize_filename(name: str) -> str:
    """Sanitize a string into a safe, cross-platform filename.

    - Replaces slashes and colons with hyphens.
    - Removes forbidden filesystem characters.
    - Collapses consecutive whitespace and hyphens.
    - Strips leading and trailing dots, spaces, and hyphens.
    """
    if not name:
        return ""

    # Replace path separators and colons with a readable separator
    sanitized = re.sub(r"[/\\:]", " - ", name)

    # Strip forbidden filesystem characters
    sanitized = re.sub(FORBIDDEN_CHARS, "", sanitized)

    # Collapse multiple whitespace characters
    sanitized = re.sub(r"\s+", " ", sanitized)

    # Collapse multiple hyphens with spaces
    sanitized = re.sub(r"(\s*-\s*)+", " - ", sanitized)

    # Strip leading/trailing dots, spaces, hyphens
    sanitized = sanitized.strip(" .-\t\r\n")

    return sanitized
