from .models import CalibreBook, DeviceBook


def build_calibre_lpaths_by_collection(
    calibre_books: dict[int, CalibreBook],
    device_books: dict[str, DeviceBook],
) -> dict[str, set[str]]:
    """
    Build the KOReader lpaths for each Calibre collection.

    Only books that can be resolved to a book on the connected KOReader
    device participate.
    """

    result: dict[str, set[str]] = {}

    for book in calibre_books.values():
        device_book = device_books.get(book["uuid"])

        if device_book is None:
            continue

        lpath = device_book["lpath"]

        for collection_name in book["collections"]:
            result.setdefault(
                collection_name,
                set(),
            ).add(lpath)

    return result


def rebase_calibre_collections(
    previous_base: dict[str, set[int]],
    current_desired: dict[str, set[int]],
    new_base: dict[str, set[int]],
    excluded_collections: set[str],
) -> dict[str, set[int]]:
    """
    Rebase pending Calibre changes onto a new KOReader base.

    ``previous_base`` is the KOReader state represented in Calibre before
    the current pending Grid changes.

    ``current_desired`` is the current Calibre desired state, including
    changes made in the Grid since ``previous_base`` was established.

    ``new_base`` is the newly retrieved complete KOReader state.

    Changes made directly in KOReader since ``previous_base`` are preserved.
    Pending Calibre changes are reapplied on top of ``new_base``.

    Excluded collections are taken exclusively from ``new_base`` and are
    never affected by Calibre changes.
    """

    previous_names = set(previous_base)
    desired_names = set(current_desired)

    added_collections = desired_names - previous_names
    removed_collections = previous_names - desired_names

    result: dict[str, set[int]] = {}

    for collection_name, book_ids in new_base.items():
        if collection_name in excluded_collections:
            result[collection_name] = set(book_ids)
            continue

        if collection_name in removed_collections:
            continue

        if collection_name in added_collections:
            result[collection_name] = set(current_desired[collection_name])
            continue

        previous_memberships = previous_base.get(
            collection_name,
            set(),
        )
        desired_memberships = current_desired.get(
            collection_name,
            set(),
        )

        pending_additions = desired_memberships - previous_memberships
        pending_removals = previous_memberships - desired_memberships

        memberships = (set(book_ids) | pending_additions) - pending_removals

        result[collection_name] = memberships

    # Collections created in Calibre since the previous base must survive
    # even when they do not exist in the new KOReader base.
    for collection_name in added_collections:
        if collection_name in excluded_collections:
            continue

        if collection_name not in new_base:
            result[collection_name] = set(current_desired[collection_name])

    return result


def build_sync_update(
    calibre_collections: dict[str, set[int]],
    calibre_books: dict[int, CalibreBook],
    device_books: dict[str, DeviceBook],
    koreader_collections: dict[str, set[str]],
    excluded_collections: set[str],
) -> dict[str, dict[str, set[str]] | set[str]]:
    """
    Build an UPDATE_COLLECTIONS payload that makes KOReader match Calibre.

    GET_COLLECTIONS is the complete current KOReader state.

    Collections present in KOReader but absent from Calibre are removed.
    Collections present in Calibre but absent from KOReader are created.
    Membership differences are synchronized directly.

    Excluded collections are ignored completely.
    """

    calibre_lpaths = build_calibre_lpaths_by_collection(
        calibre_books,
        device_books,
    )

    managed_lpaths = {device_book["lpath"] for device_book in device_books.values()}

    # Include collections that currently have no resolvable books.
    desired_collections = set(calibre_collections) - excluded_collections

    current_collections = set(koreader_collections) - excluded_collections

    add_collections = desired_collections - current_collections

    remove_collections = {
        collection_name
        for collection_name in current_collections - desired_collections
        if koreader_collections[collection_name] <= managed_lpaths
    }

    add: dict[str, set[str]] = {}
    remove: dict[str, set[str]] = {}

    for collection_name in desired_collections & current_collections:
        desired_files = calibre_lpaths.get(
            collection_name,
            set(),
        )
        current_files = koreader_collections[collection_name]

        files_to_add = desired_files - current_files
        files_to_remove = (current_files & managed_lpaths) - desired_files

        if files_to_add:
            add[collection_name] = files_to_add

        if files_to_remove:
            remove[collection_name] = files_to_remove

    for collection_name in add_collections:
        files = calibre_lpaths.get(
            collection_name,
            set(),
        )

        if files:
            add[collection_name] = files

    update: dict[str, dict[str, set[str]] | set[str]] = {}

    if add:
        update["add"] = add

    if remove:
        update["remove"] = remove

    if add_collections:
        update["add_collections"] = add_collections

    if remove_collections:
        update["remove_collections"] = remove_collections

    return update


def build_collection_update_payload(
    update: dict[str, dict[str, set[str]] | set[str]],
) -> dict[str, dict[str, list[str]] | list[str]]:
    """
    Convert the internal collection update representation into a JSON-native
    protocol payload.

    Internal sets are converted to lists because the wireless protocol must
    send ordinary JSON arrays, not Calibre's special set representation.
    """

    payload: dict[str, dict[str, list[str]] | list[str]] = {}

    for key, value in update.items():
        if isinstance(value, set):
            payload[key] = sorted(
                value,
                key=str.casefold,
            )
            continue

        payload[key] = {
            collection_name: sorted(
                files,
                key=str.casefold,
            )
            for collection_name, files in value.items()
        }

    return payload
