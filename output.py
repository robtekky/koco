from pathlib import Path

from .models import Diff


def format_diff(
    diff: Diff,
) -> str:
    result = [
        "KOReader COLLECTION DIFF",
        "",
        "Source:",
        "  KOReader: collection.lua",
        "  Calibre:  #koreader_collections",
        "",
        "Book identity:",
        "  Calibre UUID -> device lpath",
        "",
        "=" * 72,
    ]

    if not diff:
        result.extend(
            [
                "NO DIFFERENCES",
                "",
                "KOReader and Calibre have identical",
                "collection membership for managed books.",
            ]
        )

        return "\n".join(result)

    added_count = 0
    removed_count = 0

    for collection_name in sorted(
        diff,
        key=str.casefold,
    ):
        changes = diff[collection_name]

        result.extend(
            [
                "",
                f"[{collection_name}]",
            ]
        )

        for path in sorted(
            changes["added"],
            key=str.casefold,
        ):
            result.append(
                f"+ {Path(path).name}",
            )

            added_count += 1

        for path in sorted(
            changes["removed"],
            key=str.casefold,
        ):
            result.append(
                f"- {Path(path).name}",
            )

            removed_count += 1

    result.extend(
        [
            "",
            "=" * 72,
            "",
            f"Added   : {added_count}",
            f"Removed : {removed_count}",
            "",
            "Changes will be written to collection.lua.",
        ]
    )

    return "\n".join(result)
