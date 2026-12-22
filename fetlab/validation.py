"""Shared finite-real input validation for the Lab 06 analyzer."""
import math
import numbers


class ValidationError(ValueError):
    """Raised when an input is missing, of the wrong type, or outside its domain."""


def _check(name, value):
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        raise ValidationError(f"{name} must be a real number (got {value!r})")
    value = float(value)
    if not math.isfinite(value):
        raise ValidationError(f"{name} must be finite (got {value!r})")
    return value


def real(name, value, *, gt=None, ge=None, lt=None, le=None, nonzero=False):
    """Validate and return a finite real scalar with optional bounds."""
    v = _check(name, value)
    if gt is not None and not v > gt:
        raise ValidationError(f"{name} must be > {gt} (got {v:g})")
    if ge is not None and not v >= ge:
        raise ValidationError(f"{name} must be >= {ge} (got {v:g})")
    if lt is not None and not v < lt:
        raise ValidationError(f"{name} must be < {lt} (got {v:g})")
    if le is not None and not v <= le:
        raise ValidationError(f"{name} must be <= {le} (got {v:g})")
    if nonzero and v == 0.0:
        raise ValidationError(f"{name} must be non-zero")
    return v


def positive(name, value):
    return real(name, value, gt=0.0)


def nonnegative(name, value):
    return real(name, value, ge=0.0)


def negative(name, value):
    return real(name, value, lt=0.0)
