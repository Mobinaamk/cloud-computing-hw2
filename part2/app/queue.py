"""A FIFO queue stored as one UTF-8 name per line."""

from pathlib import Path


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


def join(path: str | Path, name: str) -> int:
    name = validate_name(name)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    names = _read(path)
    names.append(name)
    path.write_text("\n".join(names) + "\n", encoding="utf-8")
    return len(names)


def take(path: str | Path) -> str:
    path = Path(path)
    names = _read(path)
    if not names:
        raise LookupError("empty")
    name = names.pop(0)
    path.write_text("".join(item + "\n" for item in names), encoding="utf-8")
    return name
