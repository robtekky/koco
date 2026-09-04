import os

from .models import CalibreBook

COLLECTION_COLUMN_LABEL = "koreader_collections"
COLLECTION_COLUMN_PREF = "koreader_collections_column"
EMPTY_COLLECTIONS_PREF = "koreader_collections_empty"


def build_calibre_state(
    db,
) -> tuple[dict[str, set[int]], dict[int, CalibreBook]]:
    """
    Build the Calibre collection/book state from the database API.
    """

    books: dict[int, CalibreBook] = {}
    collections: dict[str, set[int]] = {}

    has_collection_column_var = "#koreader_collections" in db.field_metadata

    for book_id in db.all_book_ids():
        metadata = db.get_metadata(
            book_id,
            get_cover=False,
            get_user_categories=False,
            cover_as_data=False,
        )

        uuid = metadata.uuid

        if not uuid:
            continue

        if has_collection_column_var:
            value = db.field_for(
                "#koreader_collections",
                book_id,
                default_value=(),
            )
        else:
            value = ()

        if value is None:
            value = ()

        if not isinstance(value, (tuple, list)):
            value = (value,)

        book_collections = {
            str(collection_name).strip()
            for collection_name in value
            if str(collection_name).strip()
        }

        books[book_id] = {
            "id": book_id,
            "uuid": str(uuid),
            "collections": book_collections,
        }

        for collection_name in book_collections:
            collections.setdefault(
                collection_name,
                set(),
            ).add(book_id)

    for collection_name in get_empty_collections(db):
        collections.setdefault(
            collection_name,
            set(),
        )

    return collections, books


def has_collection_column(
    db,
) -> bool:
    return "#koreader_collections" in db.field_metadata


def is_collection_column_owned(
    db,
    column_name: str,
) -> bool:
    return db.pref(COLLECTION_COLUMN_PREF) == column_name


def create_collection_column(
    db,
    column_name: str,
) -> None:
    db.create_custom_column(
        label=COLLECTION_COLUMN_LABEL,
        name=column_name,
        datatype="text",
        is_multiple=True,
        editable=True,
        display={},
    )

    db.set_pref(
        COLLECTION_COLUMN_PREF,
        column_name,
    )


def build_calibre_collections_from_koreader(
    koreader_collections: dict[str, set[str]],
    calibre_books: dict[int, CalibreBook],
    db,
) -> dict[str, set[int]]:
    """
    Convert the KOReader collection state into Calibre collection state.

    Collection names are preserved even when they have no resolvable books.
    Only memberships that can be resolved to a Calibre book are included.

    Excluded collections are preserved as collection names but their
    memberships are not managed by this plugin.
    """

    calibre_filename_to_book_id: dict[str, int | None] = {}

    for book_id in calibre_books:
        for filename in db.format_files(book_id).values():
            if filename in calibre_filename_to_book_id:
                calibre_filename_to_book_id[filename] = None
            else:
                calibre_filename_to_book_id[filename] = book_id

    result: dict[str, set[int]] = {
        collection_name: set() for collection_name in koreader_collections
    }

    for collection_name, lpaths in koreader_collections.items():
        for lpath in lpaths:
            filename = os.path.basename(lpath)
            book_id = calibre_filename_to_book_id.get(filename)

            if book_id is None:
                continue

            result[collection_name].add(book_id)

    return result


def get_empty_collections(
    db,
) -> set[str]:
    value = db.pref(EMPTY_COLLECTIONS_PREF)

    if not isinstance(value, list):
        return set()

    return {name.strip() for name in value if isinstance(name, str) and name.strip()}


def set_empty_collections(
    db,
    collections: set[str],
) -> None:
    db.set_pref(
        EMPTY_COLLECTIONS_PREF,
        sorted(
            {name.strip() for name in collections if name.strip()},
            key=str.casefold,
        ),
    )
