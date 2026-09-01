import re

from .models import Diff, ParsedCollection


def lua_escape(
    value: str,
) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def insert_books_into_collection_block(
    block_lines: list[str],
    added_files: set[str],
) -> list[str]:
    """
    Add only the specified books.

    The next numeric index and next book order are calculated from
    the CURRENT block_lines, so this also works correctly when books
    were removed immediately before the insertion.

    Existing book orders, collection settings, filter, and all other
    existing content remain unchanged.
    """

    if not added_files:
        return block_lines

    existing_indices = []
    existing_book_orders = []

    in_book_entry = False

    for line in block_lines:
        numeric_match = re.match(
            r"\s*\[(\d+)\]\s*=\s*\{\s*$",
            line,
        )

        if numeric_match:
            existing_indices.append(int(numeric_match.group(1)))
            in_book_entry = True
            continue

        if re.match(
            r'\s*\["settings"\]\s*=\s*\{\s*$',
            line,
        ):
            in_book_entry = False
            continue

        order_match = re.match(
            r'\s*\["order"\]\s*=\s*(\d+)\s*,?\s*$',
            line,
        )

        if order_match and in_book_entry:
            existing_book_orders.append(int(order_match.group(1)))

    next_index = max(existing_indices) + 1 if existing_indices else 1

    next_order = max(existing_book_orders) + 1 if existing_book_orders else 1

    settings_index = None

    for index, line in enumerate(block_lines):
        if re.match(
            r'\s*\["settings"\]\s*=\s*\{',
            line,
        ):
            settings_index = index
            break

    if settings_index is None:
        raise ValueError("Collection block has no settings section")

    indent = "        "

    new_lines = []

    for path in sorted(
        added_files,
        key=str.casefold,
    ):
        new_lines.extend(
            [
                f"{indent}[{next_index}] = {{\n",
                (f'{indent}    ["file"] = "{lua_escape(path)}",\n'),
                f'{indent}    ["order"] = {next_order},\n',
                f"{indent}}},\n",
            ]
        )

        next_index += 1
        next_order += 1

    return block_lines[:settings_index] + new_lines + block_lines[settings_index:]


def remove_books_from_collection_block(
    block_lines: list[str],
    removed_files: set[str],
) -> list[str]:
    """
    Remove the specified book entries.

    Remaining book entries are renumbered consecutively from [1].
    Their existing "order" values and all other content remain unchanged.

    The "settings" section is not modified.
    """

    if not removed_files:
        return block_lines

    result = []

    index = 0
    next_numeric_index = 1

    while index < len(block_lines):
        line = block_lines[index]

        numeric_match = re.match(
            r"(\s*)\[(\d+)\]\s*=\s*\{\s*$",
            line,
        )

        if not numeric_match:
            result.append(line)
            index += 1
            continue

        entry_start = index
        entry_depth = 0
        entry_file = None

        while index < len(block_lines):
            entry_line = block_lines[index]

            cleaned = re.sub(
                r'"(?:\\.|[^"\\])*"',
                '""',
                entry_line,
            )

            file_match = re.match(
                r'\s*\["file"\]\s*=\s*"(.*)"\s*,?\s*$',
                entry_line,
            )

            if file_match:
                entry_file = file_match.group(1)

            entry_depth += cleaned.count("{")
            entry_depth -= cleaned.count("}")

            index += 1

            if entry_depth == 0:
                break

        if entry_file in removed_files:
            continue

        entry_lines = block_lines[entry_start:index]

        entry_lines[0] = re.sub(
            r"\[(\d+)\]",
            f"[{next_numeric_index}]",
            entry_lines[0],
            count=1,
        )

        result.extend(entry_lines)
        next_numeric_index += 1

    return result


def create_collection_block(
    collection_name: str,
    files: set[str],
    collection_order: int,
) -> list[str]:
    """
    Create a completely new collection.

    Only used when the collection exists in Calibre but does not yet
    exist in KOReader.
    """

    lines = [
        f'    ["{lua_escape(collection_name)}"] = {{\n',
    ]

    order = 1
    index = 1

    for path in sorted(
        files,
        key=str.casefold,
    ):
        lines.extend(
            [
                f"        [{index}] = {{\n",
                (f'            ["file"] = "{lua_escape(path)}",\n'),
                f'            ["order"] = {order},\n',
                "        },\n",
            ]
        )

        index += 1
        order += 1

    lines.extend(
        [
            '        ["settings"] = {\n',
            f'            ["order"] = {collection_order},\n',
            "        },\n",
            "    },\n",
        ]
    )

    return lines


def apply_diff(
    lines: list[str],
    collections: dict[str, ParsedCollection],
    diff: Diff,
) -> list[str]:
    """
    Apply only the membership changes contained in the diff.

    Existing collection metadata is preserved. Numeric book indexes are
    compacted after removals. New book orders are assigned after the
    highest existing book order.
    """

    if not diff:
        return list(lines)

    modified_blocks = {}

    for collection_name, changes in diff.items():
        if collection_name not in collections:
            continue

        collection_data = collections[collection_name]

        block_lines = lines[collection_data["start"] : collection_data["end"] + 1]

        block_lines = remove_books_from_collection_block(
            block_lines,
            changes["removed"],
        )

        block_lines = insert_books_into_collection_block(
            block_lines,
            changes["added"],
        )

        modified_blocks[collection_name] = block_lines

    output = []

    index = 0

    while index < len(lines):
        collection_name = None

        for name, data in collections.items():
            if data["start"] == index:
                collection_name = name
                break

        if collection_name is None:
            output.append(lines[index])
            index += 1
            continue

        collection_data = collections[collection_name]

        if collection_name in modified_blocks:
            output.extend(modified_blocks[collection_name])

        else:
            output.extend(lines[collection_data["start"] : collection_data["end"] + 1])

        index = collection_data["end"] + 1

    new_collections = [
        collection_name
        for collection_name in diff
        if (collection_name not in collections and diff[collection_name]["added"])
    ]

    if not new_collections:
        return output

    existing_orders = []

    for collection_data in collections.values():
        settings_order = collection_data.get("settings_order")

        if settings_order is not None:
            existing_orders.append(settings_order)

    next_collection_order = max(existing_orders) + 1 if existing_orders else 1

    closing_index = None

    for index in range(
        len(output) - 1,
        -1,
        -1,
    ):
        if output[index].strip() == "}":
            closing_index = index
            break

    if closing_index is None:
        raise ValueError("Could not find closing brace of root collection table")

    new_blocks = []

    for collection_name in sorted(
        new_collections,
        key=str.casefold,
    ):
        changes = diff[collection_name]

        new_blocks.extend(
            create_collection_block(
                collection_name,
                changes["added"],
                next_collection_order,
            )
        )

        next_collection_order += 1

    output[closing_index:closing_index] = new_blocks

    return output
