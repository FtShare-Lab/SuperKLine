"""Local FtShare settings separated by host, independent of the plugin install directory."""
import os
from pathlib import Path

from tools.fetch import _read_ftshare_key_file, _write_private_ftshare_file


def _path(workbuddy: bool) -> Path:
    directory = Path.home() / ".config" / ("superkline-workbuddy" if workbuddy else "superkline-codex")
    path = directory / "ftshare.json"
    if directory.is_symlink() or path.is_symlink():
        raise OSError("Invalid credential location")
    if os.name == "posix" and directory.exists() and directory.stat().st_uid != os.getuid():
        raise OSError("Invalid credential directory owner")
    return path


def read(workbuddy: bool) -> str:
    try:
        return _read_ftshare_key_file(_path(workbuddy))
    except OSError:
        return ""


def save(workbuddy: bool, value: str) -> None:
    _write_private_ftshare_file(_path(workbuddy), value)


def clear(workbuddy: bool) -> None:
    _path(workbuddy).unlink(missing_ok=True)
