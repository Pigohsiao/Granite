"""Conservative, in-memory HTML subset for the read-only preview."""

from html import escape
from html.parser import HTMLParser
from urllib.parse import urlsplit


class _Sanitizer(HTMLParser):
    allowed = {'p', 'div', 'span', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'b', 'strong', 'i', 'em', 'u', 's', 'br', 'hr', 'ul', 'ol', 'li', 'pre', 'code', 'blockquote', 'table', 'thead', 'tbody', 'tfoot', 'tr', 'th', 'td', 'a'}
    void = {'br', 'hr'}
    blocked = {'head', 'script', 'style', 'iframe', 'object', 'embed', 'svg', 'math', 'template', 'form', 'textarea', 'select', 'button'}
    blocked_void = {'embed'}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.output = []
        self.block_stack = []

    def handle_starttag(self, tag, attrs):
        if self.block_stack:
            if tag in self.blocked and tag not in self.blocked_void:
                self.block_stack.append(tag)
            return
        if tag in self.blocked:
            if tag not in self.blocked_void:
                self.block_stack.append(tag)
            return
        attributes = dict(attrs)
        if tag == 'img':
            self.output.append(escape(attributes.get('alt') or ''))
            return
        if tag not in self.allowed:
            return
        safe = []
        if tag == 'a':
            href = attributes.get('href') or ''
            if self._safe_href(href):
                safe.append(('href', href))
            anchor_id = attributes.get('id') or attributes.get('name')
            if anchor_id and all(c.isalnum() or c in '-_:. ' for c in anchor_id):
                safe.append(('name', anchor_id))
        if tag in {'td', 'th'}:
            for key in ('colspan', 'rowspan'):
                value = attributes.get(key) or ''
                if len(value) <= 3 and value.isascii() and value.isdigit() and 1 <= int(value) <= 100:
                    safe.append((key, value))
        rendered = ''.join(f' {key}="{escape(value, quote=True)}"' for key, value in safe)
        self.output.append(f'<{tag}{rendered}>')

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in self.void:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if self.block_stack:
            if tag == self.block_stack[-1]:
                self.block_stack.pop()
            return
        if tag in self.allowed and tag not in self.void:
            self.output.append(f'</{tag}>')

    def handle_data(self, data):
        if not self.block_stack:
            self.output.append(escape(data))

    @staticmethod
    def _safe_href(value):
        if not value or any(ord(c) < 33 or ord(c) == 127 or c == '\\' for c in value):
            return False
        if value.startswith('#'):
            return True
        try:
            url = urlsplit(value)
            return url.scheme.casefold() in {'http', 'https'} and bool(url.hostname) and not url.username and not url.password and url.port != 0
        except ValueError:
            return False


class HtmlService:
    @staticmethod
    def render(source: str) -> str:
        parser = _Sanitizer()
        parser.feed(source)
        parser.close()
        return ''.join(parser.output)
