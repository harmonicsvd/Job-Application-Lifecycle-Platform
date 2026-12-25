import re
from html import unescape
from html.parser import HTMLParser


class _TextExtractor(HTMLParser):
    """Minimal HTML -> plain text extractor. Skips script/style content and
    turns block-level tags into newlines so the text stays readable."""

    BLOCK_TAGS = {"p", "div", "br", "li", "tr", "td", "th", "h1", "h2", "h3", "h4", "h5", "h6", "section", "article", "table"}
    SKIP_TAGS = {"script", "style", "head"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self._skip_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP_TAGS:
            self._skip_depth += 1
        elif tag in self.BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP_TAGS and self._skip_depth:
            self._skip_depth -= 1
        elif tag in self.BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self._skip_depth:
            self.parts.append(data)


def html_to_text(html: str) -> str:
    """Convert an HTML email body to readable plain text.

    Plain-text input passes through nearly unchanged (entities unescaped,
    whitespace collapsed)."""
    if not html:
        return ""
    parser = _TextExtractor()
    try:
        parser.feed(html)
        parser.close()
        text = "".join(parser.parts)
    except Exception:
        # Malformed HTML - fall back to crude tag stripping
        text = re.sub(r"<[^>]+>", " ", html)
    text = unescape(text)
    # Collapse runs of spaces/tabs but keep single newlines; drop >1 blank lines
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    return text.strip()
