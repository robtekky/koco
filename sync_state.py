from .device import collection_book_path
from .models import (
    CalibreBook,
    DeviceBook,
    Diff,
    KoreaderCollection,
    KoreaderFile,
    ManagedBook,
    ParsedCollection,
)


def build_koreader_state(
    collections: dict[str, ParsedCollection],
) -> dict[str, KoreaderCollection]:
    """
    Convert parsed collection.lua data into the KOReader state used by
    the synchronizer.

    The collection and book numeric indexes are preserved exactly.
    """

    result: dict[str, KoreaderCollection] = {}

    for collection_name, data in collections.items():
        files: dict[str, KoreaderFile] = {}

        for original_path, entry in data["files"].items():
            files[original_path] = {
                "path": original_path,
                "index": entry["index"],
                "order": entry["order"],
            }

        result[collection_name] = {
            "files": files,
            "settings_order": data["settings_order"],
        }

    return result


def build_managed_book_index(
    calibre_books: dict[int, CalibreBook],
    device_books: dict[str, DeviceBook],
) -> dict[str, ManagedBook]:
    """
    Build the Calibre-book subset that can be resolved to a book on the
    connected KOReader device.

    The resulting key is the KOReader lpath used in collection.lua.
    """

    managed: dict[str, ManagedBook] = {}

    for book_id, book in calibre_books.items():
        device_book = device_books.get(book["uuid"])

        if device_book is None:
            continue

        lpath = collection_book_path(
            device_book["lpath"],
        )

        managed[lpath] = {
            "book_id": book_id,
            "uuid": book["uuid"],
            "path": lpath,
            "collections": book["collections"],
        }

    return managed


def build_diff(
    calibre_collections: dict[str, set[int]],
    managed_collections: set[str],
    calibre_books: dict[int, CalibreBook],
    device_books: dict[str, DeviceBook],
    koreader_state: dict[str, KoreaderCollection],
    excluded_collections: set[str],
) -> Diff:
    """
    Calculate collection membership changes.

    Only books that can be resolved to a connected KOReader device
    participate in the comparison.

    Collections in excluded_collections are ignored completely.

    A managed collection may legitimately have no books assigned in
    Calibre; it remains part of the comparison because managed_collections
    is persisted independently.
    """

    managed_books = build_managed_book_index(
        calibre_books,
        device_books,
    )

    managed_lpaths_by_collection: dict[str, set[str]] = {}

    for lpath, book in managed_books.items():
        for collection_name in book["collections"]:
            managed_lpaths_by_collection.setdefault(
                collection_name,
                set(),
            ).add(lpath)

    diff: Diff = {}

    all_collections = (set(calibre_collections) | set(managed_collections)) - set(
        excluded_collections
    )

    for collection_name in sorted(
        all_collections,
        key=str.casefold,
    ):
        calibre_lpaths = managed_lpaths_by_collection.get(
            collection_name,
            set(),
        )

        koreader_files = koreader_state.get(
            collection_name,
            {},
        ).get(
            "files",
            {},
        )

        # Only KOReader files that correspond to books managed by
        # Calibre participate in the comparison.
        managed_koreader_lpaths = set(koreader_files) & set(managed_books)

        added_lpaths = calibre_lpaths - managed_koreader_lpaths

        removed_lpaths = managed_koreader_lpaths - calibre_lpaths

        if added_lpaths or removed_lpaths:
            diff[collection_name] = {
                "added": {managed_books[lpath]["path"] for lpath in added_lpaths},
                "removed": {koreader_files[lpath]["path"] for lpath in removed_lpaths},
            }

    return diff
