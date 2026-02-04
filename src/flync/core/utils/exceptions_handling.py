from typing import Any, List, Optional, Tuple, Type

from pydantic import ValidationError
from pydantic_core import ErrorDetails

from flync.core.base_models.base_model import FLYNCBaseModel

FATAL_ERROR_TYPES = {"extra_forbid", "fatal", "missing"}


def delete_at_loc(data: Any, loc: Tuple):
    """Helper function to remove the key/item by
    loc(path to an element within the object).

    Args:
        data (Any): data to remove the item from.

        loc (Tuple): path to the location of item to remove.
    """
    if not loc:
        return

    cur = data

    for key in loc[:-1]:
        if isinstance(cur, dict) and key in cur:
            cur = cur[key]
        elif (
            isinstance(cur, list)
            and isinstance(key, int)
            and 0 <= key < len(cur)
        ):
            cur = cur[key]
        else:
            return

    last = loc[-1]
    if isinstance(cur, dict) and last in cur:
        del cur[last]
    elif (
        isinstance(cur, list)
        and isinstance(last, int)
        and 0 <= last < len(cur)
    ):
        cur.pop(last)


def validate_with_policy(
    model: Type[FLYNCBaseModel], data: Any
) -> Tuple[Optional[FLYNCBaseModel], List]:
    """Helper function to perform model validation from the given data,
    collect errors with different severity and perform action
    based on severity.

    Args:
        model (Type[FLYNCBaseModel]): Flync model class.

        data (Any): data to validate and instantiate the model with.

    Returns:
        Tuple[Optional[FLYNCBaseModel], List] - tuple with model instance
        or None and list of errors.

    Raises:
        ValidationError
    """

    working = data
    collected_errors: List[ErrorDetails] = []

    try:
        return model.model_validate(working), []
    except ValidationError as ve:
        errs = ve.errors()
        collected_errors.extend(errs)

        if any(e.get("type") in FATAL_ERROR_TYPES for e in errs):
            # CASE: Fatal
            # Re-raise original ValidationError
            raise

        minor_errs = [e for e in errs if e.get("type") == "minor"]
        for me in minor_errs:
            # CASE: Minor
            # Remove the failing field from original data object
            loc = tuple(me.get("loc") or ())
            delete_at_loc(working, loc)

    try:
        model_object = model.model_validate(working)
        return model_object, collected_errors
    except ValidationError as ve2:
        errs2 = ve2.errors()
        collected_errors.extend(errs2)

        if any(e.get("type") in FATAL_ERROR_TYPES for e in errs):
            # CASE: Fatal
            # Re-raise original ValidationError
            raise

        # In case there are not majors, but some minor issues left
        return None, collected_errors
