from pathlib import Path
from types import SimpleNamespace

from PySide6.QtCore import QUrl
from PySide6.QtGui import QTextDocument, QTextTable

from pigo_notes.ui.main_window import MainWindow


def test_html_tree_render_context_and_mixed_history(qt_app, isolated_config):
    root = isolated_config.vault_root
    (root / 'a.md').write_text('# Markdown', encoding='utf-8')
    source = '<h1>HTML</h1><p>**literal**</p><table><tr><td>A</td><td>B</td></tr></table>'
    (root / 'b.HTML').write_text(source, encoding='utf-8')
    before = (root / 'b.HTML').read_bytes()
    window = MainWindow(isolated_config)
    window._set_current_note(Path('a.md'))
    window.note_details.properties_text.setText('stale')
    window.note_details.backlink_list.addItem('stale')
    item = next(window.note_tree.topLevelItem(i) for i in range(window.note_tree.topLevelItemCount()) if window.note_tree.topLevelItem(i).text(0) == 'b.HTML')
    window.note_tree.setCurrentItem(item)
    window._open_selected_note()
    assert window.current_note == Path('b.HTML')
    assert '**literal**' in window.note_preview.toPlainText()
    assert any(isinstance(f, QTextTable) for f in window.note_preview.document().rootFrame().childFrames())
    assert window.note_details.backlink_list.count() == 0
    assert 'stale' not in window.note_details.properties_text.text()
    window._note_context_finished(0, Path('a.md'), {'stale': 1}, [Path('x.md')], '')
    assert 'stale' not in window.note_details.properties_text.text()
    window.increase_preview_font()
    assert window.preview_font_size == 17
    assert (root / 'b.HTML').read_bytes() == before
    window._move_reading_history(-1)
    assert window.current_note == Path('a.md')
    window._move_reading_history(1)
    assert window.current_note == Path('b.HTML')
    window.close()


def test_html_never_requests_markdown_context_and_resources_are_blocked(qt_app, isolated_config, monkeypatch):
    (isolated_config.vault_root / 'page.html').write_text('<img src="https://example.com/x" alt="alt">', encoding='utf-8')
    window = MainWindow(isolated_config)
    calls = []
    monkeypatch.setattr(window._index_controller, 'request_note_context', lambda *args, **kwargs: calls.append(args))
    window._set_current_note(Path('page.html'))
    assert calls == []
    assert 'alt' in window.note_preview.toPlainText()
    assert window.note_preview.loadResource(QTextDocument.ResourceType.ImageResource, QUrl('https://example.com/x')) is None
    assert window.note_preview.loadResource(QTextDocument.ResourceType.StyleSheetResource, QUrl('file:///secret')) is None
    window._note_context_finished(0, Path('page.html'), {'late': 1}, [Path('x.md')], '')
    assert 'late' not in window.note_details.properties_text.text()
    window.close()


def test_html_history_and_scroll_survive_new_session(qt_app, isolated_config):
    root = isolated_config.vault_root
    (root / 'a.md').write_text('# Markdown', encoding='utf-8')
    (root / 'b.htm').write_text('<p>' + ('long text<br>' * 300) + '</p>', encoding='utf-8')
    window = MainWindow(isolated_config)
    window.show()
    window._set_current_note(Path('a.md'))
    window._set_current_note(Path('b.htm'))
    qt_app.processEvents()
    window.note_preview.verticalScrollBar().setValue(100)
    window._save_preview_position()
    window.close()
    restored = MainWindow(isolated_config)
    assert Path('b.htm') in restored._reading_session.recent()
    assert restored._reading_session.position(Path('b.htm')) == 100
    restored._set_current_note(Path('b.htm'), record_history=False)
    restored.show()
    qt_app.processEvents()
    assert restored.note_preview.verticalScrollBar().value() == 100
    restored._move_reading_history(-1)
    assert restored.current_note == Path('a.md')
    restored.close()


def test_decode_failure_does_not_replace_preview_or_history(qt_app, isolated_config):
    root = isolated_config.vault_root
    (root / 'a.md').write_text('# original', encoding='utf-8')
    (root / 'bad.html').write_bytes(b'\xff')
    window = MainWindow(isolated_config)
    window._set_current_note(Path('a.md'))
    history = window._reading_session._read_state()
    item = next(window.note_tree.topLevelItem(i) for i in range(window.note_tree.topLevelItemCount()) if window.note_tree.topLevelItem(i).text(0) == 'bad.html')
    window.note_tree.setCurrentItem(item)
    window._open_selected_note()
    assert window.current_note == Path('a.md')
    assert 'original' in window.note_preview.toPlainText()
    assert window._reading_session._read_state() == history
    assert window.statusBar().currentMessage()
    window.close()


def test_failed_link_with_fragment_preserves_error(qt_app, isolated_config, monkeypatch):
    (isolated_config.vault_root / 'a.md').write_text('# original', encoding='utf-8')
    window = MainWindow(isolated_config)
    window._set_current_note(Path('a.md'))
    monkeypatch.setattr(window._index_controller, 'resolve_link', lambda *args: SimpleNamespace(status='resolved', candidates=[Path('missing.md')], fragment='section'))
    window._route_preview_link(QUrl('pigo-note://open/missing'))
    assert window.current_note == Path('a.md')
    assert '無法開啟' in window.statusBar().currentMessage()
    window.close()
