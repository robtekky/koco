from typing import Any, TypedDict


class CollectionFileEntry(TypedDict):
    index: int
    order: int | None


class ParsedCollection(TypedDict):
    files: dict[str, CollectionFileEntry]
    settings_order: int | None
    start: int
    end: int


class CalibreBook(TypedDict):
    id: int
    uuid: str
    collections: set[str]


class DeviceBook(TypedDict):
    lpath: str
    book: Any


class ManagedBook(TypedDict):
    book_id: int
    uuid: str
    path: str
    collections: set[str]


class KoreaderFile(TypedDict):
    path: str
    index: int
    order: int | None


class KoreaderCollection(TypedDict):
    files: dict[str, KoreaderFile]
    settings_order: int | None


class DiffChange(TypedDict):
    added: set[str]
    removed: set[str]


Diff = dict[str, DiffChange]


class ManagedCollections(TypedDict):
    collections: set[str]
    calibre_initialized: bool
