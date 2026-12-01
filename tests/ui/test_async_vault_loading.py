import time
from pathlib import Path
from threading import Event, Timer

from PySide6.QtWidgets import QFileDialog

from pigo_notes.services.vault_service import VaultService
from pigo_notes.ui.main_window import MainWindow


def test_switch_remains_responsive_during_slow_scan(qt_app, isolated_config, monkeypatch, tmp_path):
    target = tmp_path / 'large-vault'
    target.mkdir()
    (target / 'visible.html').write_text('<h1>visible</h1>', encoding='utf-8')
    window = MainWindow(isolated_config)
    original = VaultService.list_notes
    release = Event()

    def slow_scan(service):
        if service._vault_root == target:
            release.wait(1)
        return original(service)

    monkeypatch.setattr(VaultService, 'list_notes', slow_scan)
    monkeypatch.setattr(QFileDialog, 'getExistingDirectory', lambda *args: str(target))
    timer = Timer(0.6, release.set)
    timer.start()
    start = time.monotonic()
    window.select_vault_folder()
    elapsed = time.monotonic() - start
    release.set()
    timer.join()
    try:
        assert elapsed < 0.4, f'folder switching blocked UI for {elapsed:.2f}s'
        deadline = time.monotonic() + 5
        while window.note_tree.topLevelItemCount() == 0 and time.monotonic() < deadline:
            qt_app.processEvents()
            time.sleep(0.01)
        assert window.note_tree.topLevelItem(0).text(0) == 'visible.html'
    finally:
        window.close()


def test_stale_scan_cannot_replace_newer_folder(qt_app, isolated_config, tmp_path):
    window = MainWindow(isolated_config)
    try:
        old = window._tree_scan_id
        window._request_tree_refresh()
        window._tree_scan_finished(old, [type('Note', (), {'relative_path': Path('stale.md')})()], '')
        assert window.note_tree.topLevelItemCount() == 0
    finally:
        window.close()


def test_refresh_loads_new_files(qt_app, isolated_config):
    window = MainWindow(isolated_config)
    try:
        (isolated_config.vault_root / 'added.html').write_text('<p>added</p>', encoding='utf-8')
        window._request_tree_refresh()
        deadline = time.monotonic() + 5
        while window.note_tree.topLevelItemCount() == 0 and time.monotonic() < deadline:
            qt_app.processEvents()
            time.sleep(0.01)
        assert window.note_tree.topLevelItem(0).text(0) == 'added.html'
    finally:
        window.close()
