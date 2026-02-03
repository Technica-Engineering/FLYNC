from pydantic_core import PydanticCustomError


def err_minor(msg: str, **ctx) -> PydanticCustomError:
    """Factory that returns PydanticCustomError with error_type `minor`.
    Args:
        msg (str): error message that may contain placeholders
        cth (dict): context arguments that define key-value
        pairs to fill the placeholders in `msg`

    Returns:
        PydanticCustomError
    """
    return PydanticCustomError("minor", msg, ctx)


def err_major(msg: str, **ctx) -> PydanticCustomError:
    """Factory that returns PydanticCustomError with error_type `major`.
    Args:
        msg (str): error message that may contain placeholders
        cth (dict): context arguments that define key-value
        pairs to fill the placeholders in `msg`

    Returns:
        PydanticCustomError
    """
    return PydanticCustomError("major", msg, ctx)


def err_fatal(msg: str, **ctx) -> PydanticCustomError:
    """Factory that returns PydanticCustomError with error_type `fatal`.
    Args:
        msg (str): error message that may contain placeholders
        cth (dict): context arguments that define key-value
        pairs to fill the placeholders in `msg`

    Returns:
        PydanticCustomError
    """
    return PydanticCustomError("fatal", msg, ctx)
