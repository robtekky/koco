from pathlib import Path

from .models import CalibreBook, DeviceBook, ParsedCollection


def build_calibre_state(
    db,
) -> tuple[dict[str, set[int]], dict[int, CalibreBook]]:
    """
    Build the Calibre collection/book state from the database API.
    """

    books: dict[int, CalibreBook] = {}
    collections: dict[str, set[int]] = {}

    has_collection_column = "#koreader_collections" in db.field_metadata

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

        if has_collection_column:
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

    return collections, books


def has_collection_column(
    db,
) -> bool:
    return "#koreader_collections" in db.field_metadata


def create_collection_column(
    db,
    column_name: str,
) -> None:
    db.create_custom_column(
        label="koreader_collections",
        name=column_name,
        datatype="text",
        is_multiple=True,
        editable=True,
        display={},
    )


def initialize_collection_values(
    db,
    collections: dict[str, ParsedCollection],
    calibre_books: dict[int, CalibreBook],
    device_books: dict[str, DeviceBook],
    excluded_collections: set[str],
) -> dict[int, set[str]]:
    """
    Populate #koreader_collections from the existing KOReader state.

    Only books that can be resolved from collection.lua to a Calibre UUID
    are initialized.
    """

    device_filename_to_uuid: dict[str, str] = {}

    for uuid, data in device_books.items():
        filename = Path(data["lpath"]).name

        # Preserve the previous behaviour when duplicate filenames exist:
        # the first matching device book wins.
        device_filename_to_uuid.setdefault(
            filename,
            uuid,
        )

    calibre_uuid_to_book_id: dict[str, int] = {
        book["uuid"]: book_id for book_id, book in calibre_books.items()
    }

    initial_values: dict[int, set[str]] = {}

    for collection_name, collection_data in collections.items():
        if collection_name in excluded_collections:
            continue

        for relative_path in collection_data["files"]:
            filename = Path(relative_path).name

            matching_uuid = device_filename_to_uuid.get(
                filename,
            )

            if matching_uuid is None:
                continue

            book_id = calibre_uuid_to_book_id.get(
                matching_uuid,
            )

            if book_id is None:
                continue

            initial_values.setdefault(
                book_id,
                set(),
            ).add(collection_name)

    if initial_values:
        db.set_field(
            "#koreader_collections",
            {
                book_id: tuple(
                    sorted(
                        collection_names,
                        key=str.casefold,
                    )
                )
                for book_id, collection_names in initial_values.items()
            },
            allow_case_change=False,
        )

    return initial_values
