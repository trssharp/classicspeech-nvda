"""Detached literal copies of ClassicSpeech-owned configuration values.

ConfigObj Section is a dict subclass, but its dict(), items() and indexed
reads interpolate strings. Bypass those methods recursively, as the settings
file writer does, without changing NVDA's interpolation mode even temporarily.
"""
import copy


def to_plain_data(value):
    """Copy stored values, including defaults, without interpreting user text."""
    if isinstance(value, dict):
        return {key: to_plain_data(dict.__getitem__(value, key))
                for key in dict.keys(value)}
    if isinstance(value, (list, tuple)):
        return [to_plain_data(item) for item in value]
    if hasattr(value, 'dict') and callable(value.dict):
        # Compatibility with non-ConfigObj section adapters used by callers.
        try:
            return to_plain_data(value.dict())
        except Exception:
            pass
    try:
        return copy.deepcopy(value)
    except Exception:
        return value
