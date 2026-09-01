import json
from collections.abc import Iterable
from io import BytesIO

from .device import write_text_file
from .models import ManagedCollections


def read_managed_collections_file(
    device,
    path: str,
) -> ManagedCollections | None:
    output = BytesIO()

    try:
        device.get_file(
            path,
            output,
        )
    except Exception:  # noqa: BLE001
        return None

    output.seek(0)

    data = json.loads(
        output.read().decode("utf-8"),
    )

    collections = {
        str(collection_name).strip()
        for collection_name in data.get("collections", [])
        if str(collection_name).strip()
    }

    return {
        "collections": collections,
        "calibre_initialized": bool(
            data.get(
                "calibre_initialized",
                False,
            )
        ),
    }


def write_managed_collections_file(
    device,
    path: str,
    collections: set[str],
    calibre_initialized: bool,
) -> None:
    data = {
        "calibre_initialized": calibre_initialized,
        "collections": sorted(
            collections,
            key=str.casefold,
        ),
    }

    text = (
        json.dumps(
            data,
            ensure_ascii=False,
            indent=4,
        )
        + "\n"
    )

    write_text_file(
        device,
        path,
        text,
    )


def get_managed_collections(
    device,
    path: str,
    initial_collections: Iterable[str],
    excluded_collections: Iterable[str],
) -> ManagedCollections:
    excluded_collections = set(excluded_collections)

    managed_data = read_managed_collections_file(
        device,
        path,
    )

    if managed_data is not None:
        return {
            "collections": managed_data["collections"] - excluded_collections,
            "calibre_initialized": managed_data["calibre_initialized"],
        }

    managed_collections = set(initial_collections) - excluded_collections

    new_managed_data: ManagedCollections = {
        "collections": managed_collections,
        "calibre_initialized": False,
    }

    write_managed_collections_file(
        device,
        path,
        new_managed_data["collections"],
        new_managed_data["calibre_initialized"],
    )

    return new_managed_data
