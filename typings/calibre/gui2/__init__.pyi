from typing import Any

def error_dialog(
    parent: Any, title: str, msg: str, show: bool = False, **kwargs: Any
) -> Any: ...
def info_dialog(
    parent: Any, title: str, msg: str, show_copy_button: bool = True, **kwargs: Any
) -> Any: ...
