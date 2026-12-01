from PySide6.QtGui import QTextDocument, QTextTable

from pigo_notes.services.html_service import HtmlService


def test_rich_table_and_unicode_survive(qt_app):
    source = '<html><body><h1>中文 &amp; café</h1><p><b>bold</b></p><table><tr><td>A</td><td>B</td><td>C</td><td>D</td></tr></table></body></html>'
    output = HtmlService.render(source)
    document = QTextDocument()
    document.setHtml(output)
    assert '中文 & café' in document.toPlainText()
    tables = [child for child in document.rootFrame().childFrames() if isinstance(child, QTextTable)]
    assert tables and tables[0].columns() == 4


def test_blocks_active_content_resources_and_unsafe_urls():
    source = '''<head><meta http-equiv="refresh" content="0;url=https://bad.test"><style>@import url(https://bad.test)</style></head>
    <p onclick="evil()">safe<script>alert(1)</script><iframe>secret</iframe>
    <img src="https://bad.test/x" alt="圖示"><a href="jav&#x61;script:alert(1)">bad</a>
    <a href="https://user:pass@example.com">credentials</a><a href="https://example.com/x">good</a></p>'''
    output = HtmlService.render(source)
    assert 'safe' in output and '圖示' in output and 'good' in output
    assert 'https://example.com/x' in output
    for forbidden in ('script', 'iframe', 'onclick', 'bad.test', 'user:pass', '<img', '<style', 'alert(1)'):
        assert forbidden not in output.casefold()


def test_fragments_comments_and_malformed_markup_are_safe():
    output = HtmlService.render('<!-- hidden --><p>one &amp; two <a href="data:text/html,bad">bad<b>bold</p><p>end')
    assert 'hidden' not in output and 'data:' not in output
    assert 'one &amp; two' in output and 'bold' in output and 'end' in output


def test_huge_table_span_is_ignored_without_crash():
    output = HtmlService.render('<table><tr><td colspan="' + '9' * 5000 + '">text</td></tr></table>')
    assert 'text' in output and 'colspan' not in output


def test_lists_code_table_spans_and_schemes():
    output = HtmlService.render('''<ul><li>item</li></ul><pre><code>code</code></pre>
      <table><tr><td colspan="2" rowspan="3">cell</td></tr></table>
      <a href="HTTPS://example.com">ok</a><a href="FiLe:///a">file</a>
      <a href="//host/path">unc</a><a href="custom:foo">custom</a>
      <a href="java&#10;script:evil">control</a>''')
    for fragment in ('<ul>', '<li>', '<pre>', '<code>', 'colspan="2"', 'rowspan="3"', 'HTTPS://example.com'):
        assert fragment in output
    for fragment in ('href="FiLe:', 'href="//', 'href="custom:', 'href="java'):
        assert fragment not in output
