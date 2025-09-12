from typing import Optional

try:
    import ulid as _ulid

    def _new_ulid_str() -> str:
        return str(_ulid.new())

except Exception:  # pragma: no cover - soft fallback if ulid isn't installed
    _ulid = None
    from uuid import uuid4

    def _new_ulid_str() -> str:
        return str(uuid4()).replace("-", "")


def gen_id(prefix: str, suffix: Optional[str] = None) -> str:
    """
    Generate a public, opaque ID like:
      app_01J1XY8B6H8KQ2KQ6X6Z8Q2M6T  (ULID, lowercased)
    Falls back to a UUID-derived string if ulid-py is unavailable.
    """
    base = _new_ulid_str().lower()
    if suffix:
        return f"{prefix}_{base}_{suffix}"
    return f"{prefix}_{base}"
