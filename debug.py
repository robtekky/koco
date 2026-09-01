def is_debug_enabled():
    """
    Return whether Calibre is running in debug mode.
    """

    from calibre.constants import DEBUG

    return bool(DEBUG)


def debug_print(*args, **kwargs):
    """
    Print diagnostic output only when Calibre is running in debug mode.
    """

    if is_debug_enabled():
        print(*args, **kwargs)
