"""Minimal parsing of API responses into dataclasses, using only the standard library."""

from dataclasses import MISSING, fields
from types import NoneType, UnionType
from typing import Any, Self, Union, get_args, get_origin, get_type_hints
from uuid import UUID


def _normalize(key: str) -> str:
    """Match API keys and field names regardless of casing and underscores.

    "ValueInMgPerDl", "valueInMgPerDl" and "value_in_mg_per_dl" are all equal.
    """
    return key.replace("_", "").lower()


# pylint: disable-next=too-many-return-statements
def _convert(value: Any, hint: Any) -> Any:
    """Convert a decoded JSON value to the type given by a field annotation."""
    origin = get_origin(hint)

    if origin in (Union, UnionType):
        if value is None:
            return None
        inner = next(arg for arg in get_args(hint) if arg is not NoneType)
        return _convert(value, inner)

    if value is None:
        raise ValueError(f"Expected {hint}, got null")

    if origin is list:
        (item_hint,) = get_args(hint)
        return [_convert(item, item_hint) for item in value]

    if origin is dict:
        key_hint, value_hint = get_args(hint)
        return {
            _convert(key, key_hint): _convert(item, value_hint)
            for key, item in value.items()
        }

    if isinstance(hint, type) and issubclass(hint, Model):
        return hint.from_dict(value)

    if hint is UUID:
        return value if isinstance(value, UUID) else UUID(value)

    if hint is bool and isinstance(value, str):
        return value.strip().lower() in ("true", "1", "yes")

    if hint in (bool, int, float, str):
        return hint(value)

    return value


class Model:
    """Base class for dataclasses built from API responses."""

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Self:
        """Build an instance from a decoded JSON object. Unknown keys are ignored.

        Raises:
            ValueError: If a required field is missing or cannot be converted.
        """
        values = {_normalize(key): value for key, value in data.items()}
        hints = get_type_hints(cls)
        kwargs: dict[str, Any] = {}

        for field in fields(cls):  # type: ignore[arg-type]
            key = _normalize(field.name)
            if key in values:
                kwargs[field.name] = _convert(values[key], hints[field.name])
            elif field.default is MISSING and field.default_factory is MISSING:
                raise ValueError(f"{cls.__name__}: missing field '{field.name}'")

        return cls(**kwargs)

    @classmethod
    def from_list(cls, data: list[dict[str, Any]]) -> list[Self]:
        """Build a list of instances from a decoded JSON array."""
        return [cls.from_dict(item) for item in data]
