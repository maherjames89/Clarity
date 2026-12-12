"""Helpers shared by the components."""


def clean(text):
    # No images: a malicious search result could use an image URL to leak data. "$" is escaped to avoid LaTeX.
    return str(text).replace("![", "[").replace("$", "\\$")


def safe_url(url):
    """Only real web links, so a search result can't plant a javascript: link."""
    url = str(url).strip()
    return url if url.startswith(("https://", "http://")) else None
