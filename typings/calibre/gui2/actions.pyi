from typing import Any

class InterfaceAction:
    name: str
    action_add_menu: bool
    action_spec: tuple[str, str | None, str, str | None]
    gui: Any
    qaction: Any

    def __init__(self, parent: Any, site_customization: Any) -> None: ...
    def create_menu_action(
        self,
        menu: Any,
        unique_name: str,
        text: str,
        triggered: Any = None,
        **kwargs: Any,
    ) -> Any: ...
    def genesis(self) -> None: ...
    def shutting_down(self) -> None: ...
