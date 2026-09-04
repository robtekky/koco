from typing import TypedDict


class CollectionUpdate(TypedDict, total=False):
    add: dict[str, set[str]]
    remove: dict[str, set[str]]
    add_collections: set[str]
    remove_collections: set[str]


def normalize_semantics(
    payload: CollectionUpdate,
) -> CollectionUpdate:
    """
    Apply semantic normalization to a collection update payload.

    Rules:
    - A collection scheduled for removal cannot also have book additions
      or removals. Removing the collection already removes its memberships.
    - A collection scheduled for creation does not need an explicit
      add_collections entry when books are being added to it. Adding books
      implies creation.
    """

    result: CollectionUpdate = {}

    add = {
        collection: set(files) for collection, files in payload.get("add", {}).items()
    }
    remove = {
        collection: set(files)
        for collection, files in payload.get("remove", {}).items()
    }
    add_collections = set(payload.get("add_collections", set()))
    remove_collections = set(payload.get("remove_collections", set()))

    # Removing a collection supersedes every membership operation for it.
    for collection in remove_collections:
        add.pop(collection, None)
        remove.pop(collection, None)

    # Adding books to a collection implies that the collection must exist.
    for collection in add:
        add_collections.discard(collection)

    if add:
        result["add"] = add

    if remove:
        result["remove"] = remove

    if add_collections:
        result["add_collections"] = add_collections

    if remove_collections:
        result["remove_collections"] = remove_collections

    return result


def normalize_structure(
    payload: CollectionUpdate,
) -> CollectionUpdate:
    """
    Remove empty containers without changing the payload's meaning.

    This function performs only structural cleanup. It does not apply any
    semantic rules.
    """

    result: CollectionUpdate = {}

    add = payload.get("add", {})
    remove = payload.get("remove", {})
    add_collections = payload.get("add_collections", set())
    remove_collections = payload.get("remove_collections", set())

    if add:
        cleaned_add = {
            collection: set(files) for collection, files in add.items() if files
        }

        if cleaned_add:
            result["add"] = cleaned_add

    if remove:
        cleaned_remove = {
            collection: set(files) for collection, files in remove.items() if files
        }

        if cleaned_remove:
            result["remove"] = cleaned_remove

    if add_collections:
        result["add_collections"] = set(add_collections)

    if remove_collections:
        result["remove_collections"] = set(remove_collections)

    return result


def normalize_update(
    payload: CollectionUpdate,
) -> CollectionUpdate:
    """
    Fully normalize a collection update payload.

    Semantic normalization and structural cleanup are deliberately separate
    passes.
    """

    return normalize_structure(
        normalize_semantics(payload),
    )


def build_collection_update(
    original_memberships: dict[int, frozenset[str]],
    current_memberships: dict[int, set[str]],
    new_collections: set[str],
    removed_collections: set[str],
    book_lpaths: dict[int, str],
) -> CollectionUpdate:
    """
    Build an UPDATE_COLLECTIONS payload from collection-grid state.

    Membership changes are expressed using the KOReader logical lpath
    associated with each Calibre book.

    Books without a known device lpath are ignored.
    """

    add: dict[str, set[str]] = {}
    remove: dict[str, set[str]] = {}

    book_ids = set(original_memberships) | set(current_memberships)

    for book_id in book_ids:
        lpath = book_lpaths.get(book_id)

        if lpath is None:
            continue

        original = original_memberships.get(
            book_id,
            frozenset(),
        )

        current = current_memberships.get(
            book_id,
            set(),
        )

        added_collections = current - original
        removed_memberships = original - current

        for collection_name in added_collections:
            add.setdefault(
                collection_name,
                set(),
            ).add(lpath)

        for collection_name in removed_memberships:
            remove.setdefault(
                collection_name,
                set(),
            ).add(lpath)

    payload: CollectionUpdate = {}

    if add:
        payload["add"] = add

    if remove:
        payload["remove"] = remove

    if new_collections:
        payload["add_collections"] = set(new_collections)

    if removed_collections:
        payload["remove_collections"] = set(removed_collections)

    return normalize_update(payload)
