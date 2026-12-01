from datetime import date
from pathlib import Path

import pytest

from pigo_notes.services.vault_service import VaultService


def test_list_notes_excludes_hidden_and_system_directories(tmp_path: Path) -> None:
    (tmp_path / "Projects").mkdir()
    (tmp_path / "Projects" / "plan.md").write_text("# Plan", encoding="utf-8")
    (tmp_path / ".obsidian").mkdir()
    (tmp_path / ".obsidian" / "config.md").write_text("hidden", encoding="utf-8")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "ignored.md").write_text("hidden", encoding="utf-8")

    notes = VaultService(tmp_path).list_notes()

    assert [note.relative_path.as_posix() for note in notes] == ["Projects/plan.md"]


def test_save_and_read_note_use_utf8_and_reject_paths_outside_vault(tmp_path: Path) -> None:
    service = VaultService(tmp_path)

    service.save_note(Path("中文/測試.md"), "# 你好\n內容")

    assert service.read_note(Path("中文/測試.md")) == "# 你好\n內容"
    with pytest.raises(ValueError, match="outside the Vault"):
        service.save_note(Path("../escape.md"), "no")


def test_open_or_create_daily_note_creates_then_reuses_same_file(tmp_path: Path) -> None:
    service = VaultService(tmp_path)

    created = service.open_or_create_daily_note(date(2026, 9, 17))
    reused = service.open_or_create_daily_note(date(2026, 9, 17))

    assert created == Path("Daily Notes/2026-09-17.md")
    assert reused == created
    assert (tmp_path / created).read_text(encoding="utf-8") == "# 2026-09-17\n"


def test_discover_supported_documents_and_read_bom(tmp_path: Path) -> None:
    (tmp_path / "nested").mkdir()
    (tmp_path / "nested" / "A.HTML").write_text("\ufeff你好", encoding="utf-8")
    (tmp_path / "nested" / "B.HtM").write_text("hello", encoding="utf-8")
    (tmp_path / "nested" / "C.MD").write_text("note", encoding="utf-8")
    (tmp_path / "fake.html").mkdir()
    (tmp_path / ".hidden").mkdir()
    (tmp_path / ".hidden" / "secret.html").write_text("hidden", encoding="utf-8")
    service = VaultService(tmp_path)
    assert [n.relative_path.as_posix() for n in service.list_notes()] == [
        "nested/A.HTML", "nested/B.HtM", "nested/C.MD"
    ]
    assert service.read_note(Path("nested/A.HTML")) == "你好"


def test_discovery_excludes_symlink_to_outside_vault(tmp_path: Path) -> None:
    vault = tmp_path / 'vault'
    vault.mkdir()
    outside = tmp_path / 'outside.html'
    outside.write_text('secret', encoding='utf-8')
    try:
        (vault / 'escape.html').symlink_to(outside)
    except OSError as error:
        pytest.skip(f'symlink unavailable: {error}')
    assert VaultService(vault).list_notes() == []


def test_discovery_rejects_candidate_resolved_outside_vault(tmp_path: Path, monkeypatch) -> None:
    vault = tmp_path / 'vault'
    vault.mkdir()
    candidate = vault / 'escape.html'
    candidate.write_text('text', encoding='utf-8')
    outside = tmp_path / 'outside.html'
    outside.write_text('outside', encoding='utf-8')
    service = VaultService(vault)
    original = type(candidate).resolve
    def resolve(path, *args, **kwargs):
        return outside if path == candidate else original(path, *args, **kwargs)
    monkeypatch.setattr(type(candidate), 'resolve', resolve)
    assert service.list_notes() == []


def test_markdown_tasks_do_not_read_html(tmp_path: Path) -> None:
    from pigo_notes.services.task_service import TaskService
    (tmp_path / 'note.md').write_text('- [ ] real', encoding='utf-8')
    (tmp_path / 'page.html').write_text('- [ ] not a markdown task', encoding='utf-8')
    tasks = TaskService(VaultService(tmp_path)).list_tasks()
    assert [task.text for task in tasks] == ['real']


def test_discovery_excludes_windows_hidden_directory(tmp_path: Path, monkeypatch) -> None:
    from unittest.mock import Mock
    hidden = tmp_path / 'hidden'
    hidden.mkdir()
    (hidden / 'secret.html').write_text('secret', encoding='utf-8')
    (tmp_path / 'visible.html').write_text('visible', encoding='utf-8')
    original = type(hidden).stat
    def stat(path, *args, **kwargs):
        result = original(path, *args, **kwargs)
        if path == hidden:
            wrapped = Mock(wraps=result)
            wrapped.st_file_attributes = 2
            return wrapped
        return result
    monkeypatch.setattr(type(hidden), 'stat', stat)
    assert [n.relative_path.name for n in VaultService(tmp_path).list_notes()] == ['visible.html']
