"""Safe UTF-8 access to a fixed Markdown Vault."""

from datetime import date
from pathlib import Path
import os
import stat

from pigo_notes.models import Note


class VaultService:
    _SKIPPED_DIRECTORIES = {".git", ".obsidian"}

    def __init__(self, vault_root: Path) -> None:
        self._vault_root = vault_root.resolve()

    def list_notes(self) -> list[Note]:
        notes: list[Note] = []
        for current, directories, filenames in os.walk(self._vault_root, topdown=True, followlinks=False):
            parent = Path(current)
            kept = []
            for name in directories:
                folder = parent / name
                if name.startswith('.') or self._is_hidden(folder) or folder.is_symlink() or (hasattr(folder, 'is_junction') and folder.is_junction()):
                    continue
                kept.append(name)
            directories[:] = kept
            for name in filenames:
                candidate = parent / name
                if name.startswith('.') or candidate.suffix.casefold() not in {".md", ".html", ".htm"} or self._is_hidden(candidate) or not candidate.is_file():
                    continue
                try:
                    candidate.resolve().relative_to(self._vault_root)
                except (OSError, ValueError):
                    continue
                notes.append(Note(candidate.relative_to(self._vault_root)))
        return sorted(notes, key=lambda note: note.relative_path.as_posix().lower())

    def read_note(self, relative_path: Path) -> str:
        return self._resolve(relative_path).read_text(encoding="utf-8-sig")

    def save_note(self, relative_path: Path, content: str) -> None:
        target = self._resolve(relative_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_suffix(target.suffix + ".tmp")
        temporary.write_text(content, encoding="utf-8", newline="")
        temporary.replace(target)

    def open_or_create_daily_note(self, note_date: date) -> Path:
        relative_path = Path("Daily Notes") / f"{note_date.isoformat()}.md"
        target = self._resolve(relative_path)
        if not target.exists():
            self.save_note(relative_path, f"# {note_date.isoformat()}\n")
        return relative_path

    def _resolve(self, relative_path: Path) -> Path:
        candidate = (self._vault_root / relative_path).resolve()
        try:
            candidate.relative_to(self._vault_root)
        except ValueError as exc:
            raise ValueError("Path is outside the Vault") from exc
        return candidate

    def _is_skipped(self, relative_path: Path) -> bool:
        current = self._vault_root
        for part in relative_path.parts:
            if part.startswith(".") or part in self._SKIPPED_DIRECTORIES:
                return True
            current = current / part
            try:
                attributes = getattr(current.stat(), "st_file_attributes", 0)
            except OSError:
                return True
            if attributes & (stat.FILE_ATTRIBUTE_HIDDEN | stat.FILE_ATTRIBUTE_SYSTEM):
                return True
        return False

    @staticmethod
    def _is_hidden(path: Path) -> bool:
        try:
            attributes = getattr(path.stat(), 'st_file_attributes', 0)
            return bool(attributes & (stat.FILE_ATTRIBUTE_HIDDEN | stat.FILE_ATTRIBUTE_SYSTEM))
        except OSError:
            return True
