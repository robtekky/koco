import re

from .models import CollectionFileEntry, ParsedCollection


def find_matching_brace(
    lines: list[str],
    start: int,
) -> int:
    depth = 0

    for index in range(start, len(lines)):
        line = lines[index]

        cleaned = re.sub(
            r'"(?:\\.|[^"\\])*"',
            '""',
            line,
        )

        depth += cleaned.count("{")
        depth -= cleaned.count("}")

        if depth == 0:
            return index

    raise ValueError("No matching closing brace found for collection block")


def parse_collection_file(
    text: str,
) -> tuple[list[str], dict[str, ParsedCollection]]:
    lines = text.splitlines(
        keepends=True,
    )

    root_start = None

    for index, line in enumerate(lines):
        if re.match(
            r"\s*return\s*\{\s*$",
            line,
        ):
            root_start = index
            break

    if root_start is None:
        raise ValueError("Could not find 'return {' in collection.lua")

    collections = {}

    depth = 1
    index = root_start + 1

    while index < len(lines):
        line = lines[index]

        cleaned = re.sub(
            r'"(?:\\.|[^"\\])*"',
            '""',
            line,
        )

        if depth == 1:
            match = re.match(
                r'\s*\["(.*)"\]\s*=\s*\{\s*$',
                line,
            )

            if match:
                collection_name = match.group(1)

                try:
                    end = find_matching_brace(
                        lines,
                        index,
                    )
                except ValueError as exc:
                    raise ValueError(
                        f"Could not parse collection {collection_name!r} "
                        f"starting at line {index + 1}"
                    ) from exc

                block_lines = lines[index : end + 1]

                files: dict[str, CollectionFileEntry] = {}

                entry_index = None
                entry_file = None
                entry_order = None
                settings_order = None

                for block_line in block_lines:
                    if re.match(
                        r'\s*\["settings"\]\s*=\s*\{\s*$',
                        block_line,
                    ):
                        continue

                    numeric_match = re.match(
                        r"\s*\[(\d+)\]\s*=\s*\{\s*$",
                        block_line,
                    )

                    if numeric_match:
                        entry_index = int(numeric_match.group(1))

                        entry_file = None
                        entry_order = None

                        continue

                    file_match = re.match(
                        r'\s*\["file"\]\s*=\s*"(.*)"\s*,?\s*$',
                        block_line,
                    )

                    if file_match and entry_index is not None:
                        entry_file = file_match.group(1)
                        continue

                    order_match = re.match(
                        r'\s*\["order"\]\s*=\s*(\d+)\s*,?\s*$',
                        block_line,
                    )

                    if order_match:
                        value = int(order_match.group(1))

                        if entry_index is not None:
                            entry_order = value

                        elif settings_order is None:
                            settings_order = value

                        continue

                    if (
                        entry_index is not None
                        and entry_file is not None
                        and re.match(
                            r"\s*\},\s*$",
                            block_line,
                        )
                    ):
                        files[entry_file] = {
                            "index": entry_index,
                            "order": entry_order,
                        }

                        entry_index = None
                        entry_file = None
                        entry_order = None

                collections[collection_name] = {
                    "files": files,
                    "settings_order": settings_order,
                    "start": index,
                    "end": end,
                }

                index = end + 1
                continue

        depth += cleaned.count("{")
        depth -= cleaned.count("}")

        index += 1

    return lines, collections
