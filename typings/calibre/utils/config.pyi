from typing import Any

class JSONConfig(dict[str, Any]):
    defaults: dict[str, Any]

    def __init__(self, rel_path: str) -> None: ...
