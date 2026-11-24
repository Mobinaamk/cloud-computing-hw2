"""A FIFO queue stored as one UTF-8 name per line."""

import fcntl
import os
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile


def validate_name(name: str) -> str:
    if not isinstance(name, str):
        raise ValueError("invalid name")
    stripped = name.strip()
    if not stripped or len(stripped) > 40 or name.splitlines() != [name]:
        raise ValueError("invalid name")
    stripped.encode("utf-8")
    return stripped


def _read(path: Path) -> list[str]:
    try:
        return path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return []


@contextmanager
def _locked(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_suffix(".lock").open("a", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def join(path: str | Path, name: str) -> int:
    name = validate_name(name)
    path = Path(path)
    with _locked(path):
        position = len(_read(path)) + 1
        with path.open("a", encoding="utf-8") as queue:
            queue.write(name + "\n")
        return position


def take(path: str | Path) -> str:
    path = Path(path)
    with _locked(path):
        names = _read(path)
        if not names:
            raise LookupError("empty")
        name = names.pop(0)
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, delete=False
        ) as replacement:
            temporary_path = Path(replacement.name)
            try:
                replacement.writelines(item + "\n" for item in names)
                replacement.close()
                os.replace(temporary_path, path)
            finally:
                temporary_path.unlink(missing_ok=True)
        return name
