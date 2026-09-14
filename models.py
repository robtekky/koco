from typing import Any, TypedDict


class CalibreBook(TypedDict):
    id: int
    uuid: str
    collections: set[str]


class DeviceBook(TypedDict):
    lpath: str
    path: str
    book: Any
