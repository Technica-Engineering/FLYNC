import typing

import pydantic


class UniqueName(pydantic.BaseModel):
    NAMES: typing.ClassVar[typing.Set[str]] = set()
    name: str

    @pydantic.model_validator(mode="before")
    def ensure_unique_name(cls, val):
        if val is None:
            return val
        name = f'{cls.__name__}.{val.get("name")}'
        assert name not in cls.NAMES
        cls.NAMES.add(name)
        return val
