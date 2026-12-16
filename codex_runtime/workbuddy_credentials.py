"""Local FtShare settings shared only by WorkBuddy launchers in this OS account."""
import os
from pathlib import Path

from tools.fetch import _read_ftshare_key_file, _write_private_ftshare_file


def _path() -> Path:
    directory = Path.home() / ".config" / "superkline-workbuddy"
    path = directory / "ftshare.json"
    if directory.is_symlink() or path.is_symlink():
        raise OSError("Invalid credential location")
    if os.name == "posix" and directory.exists() and directory.stat().st_uid != os.getuid():
        raise OSError("Invalid credential directory owner")
    return path


def read() -> str:
    try:
        return _read_ftshare_key_file(_path())
    except OSError:
        return ""


def save(value: str) -> None:
    _write_private_ftshare_file(_path(), value)


def clear() -> None:
    _path().unlink(missing_ok=True)
