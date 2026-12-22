from typing import Any, ClassVar

class InterfaceActionBase:
    name: str
    description: str
    supported_platforms: ClassVar[list[str]]
    author: str
    version: tuple[int, int, int]
    actual_plugin: str
    gui: Any
    qaction: Any

    def is_customizable(self) -> bool: ...
    def config_widget(self) -> Any: ...
    def save_settings(self, config_widget: Any) -> None: ...
