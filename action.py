import json
import re
from io import BytesIO
from pathlib import Path

from calibre.devices.smart_device_app.driver import SMART_DEVICE_APP, SDBook
from calibre.gui2 import error_dialog, info_dialog
from calibre.gui2.actions import InterfaceAction

from .config import prefs


class KOReaderCollections(InterfaceAction):
    name = "KOReader Collections"

    action_spec = (
        "KOReader Collections",
        None,
        "Synchronize KOReader collections",
        None,
    )

    KOREADER_PATH = "../../koreader/"
    KOREADER_SETTINGS_PATH = KOREADER_PATH + "settings/"
    COLLECTION_PATH = KOREADER_SETTINGS_PATH + "collection.lua"
    MANAGED_COLLECTIONS_PATH = KOREADER_SETTINGS_PATH + "calibre-collections.json"
    KOREADER_BOOKS_PATH = KOREADER_PATH + "books"

    def genesis(self):
        self.qaction.triggered.connect(self.sync_collections)

    # ========================================================================
    # collection.lua
    # ========================================================================

    @staticmethod
    def find_matching_brace(lines, start):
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

    def read_collection_file(self, device):
        output = BytesIO()

        device.get_file(
            self.COLLECTION_PATH,
            output,
        )

        output.seek(0)

        return output.read().decode("utf-8")

    def write_collection_file(
        self,
        device,
        lines,
    ):
        text = "".join(lines)

        lpath = self.COLLECTION_PATH

        metadata = SDBook(
            device.PREFIX,
            lpath,
        )

        device._put_file(
            BytesIO(text.encode("utf-8")),
            lpath,
            metadata,
            0,
            1,
        )

    # ========================================================================
    # Managed collections
    # ========================================================================

    def read_managed_collections_file(self, device):
        output = BytesIO()

        try:
            device.get_file(
                self.MANAGED_COLLECTIONS_PATH,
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
        self,
        device,
        collections,
        calibre_initialized,
    ):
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

        lpath = self.MANAGED_COLLECTIONS_PATH

        metadata = SDBook(
            device.PREFIX,
            lpath,
        )

        device._put_file(
            BytesIO(text.encode("utf-8")),
            lpath,
            metadata,
            0,
            1,
        )

    @staticmethod
    def get_excluded_collections():
        return {
            str(collection_name).strip()
            for collection_name in prefs["excluded_collections"]
            if str(collection_name).strip()
        }

    def get_managed_collections(
        self,
        device,
        initial_collections,
    ):
        excluded_collections = self.get_excluded_collections()

        managed_data = self.read_managed_collections_file(
            device,
        )

        if managed_data is not None:
            return {
                "collections": (managed_data["collections"] - excluded_collections),
                "calibre_initialized": managed_data["calibre_initialized"],
            }

        managed_collections = set(initial_collections) - excluded_collections

        managed_data = {
            "collections": managed_collections,
            "calibre_initialized": False,
        }

        self.write_managed_collections_file(
            device,
            managed_data["collections"],
            managed_data["calibre_initialized"],
        )

        print()
        print("INITIAL MANAGED COLLECTIONS:")

        for collection_name in sorted(
            managed_collections,
            key=str.casefold,
        ):
            print(
                f"  {collection_name}",
            )

        return managed_data

    def parse_collection_file(self, text):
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

                    end = self.find_matching_brace(
                        lines,
                        index,
                    )

                    block_lines = lines[index : end + 1]

                    files = {}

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

    # ========================================================================
    # Device book index
    # ========================================================================
    def build_device_book_index(self):
        device = self.gui.device_manager.connected_device

        if device is None:
            raise RuntimeError("No device connected")

        device_books = device.books()

        result = {}

        for book in device_books:
            uuid = getattr(book, "uuid", None)
            lpath = getattr(book, "lpath", None)

            if not uuid or not lpath:
                continue

            result[str(uuid)] = {
                "lpath": str(lpath),
                "book": book,
            }

        return result

    # ========================================================================
    # KOReader state
    # ========================================================================

    def build_koreader_state(self, collections):
        result = {}

        for collection_name, data in collections.items():
            files = {}

            for original_path, entry in data["files"].items():
                lpath = str(Path(original_path))

                files[lpath] = {
                    "path": original_path,
                    "index": entry["index"],
                    "order": entry["order"],
                }

            result[collection_name] = {
                "files": files,
                "settings_order": data["settings_order"],
            }

        return result

    # ========================================================================
    # Calibre state
    # ========================================================================

    def build_calibre_state(self):
        db = self.gui.current_db.new_api

        collections = {}
        books = {}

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

            books[book_id] = {
                "id": book_id,
                "uuid": str(uuid),
                "collections": {
                    str(collection_name).strip()
                    for collection_name in value
                    if str(collection_name).strip()
                },
            }

            for collection_name in books[book_id]["collections"]:
                collections.setdefault(
                    collection_name,
                    set(),
                ).add(book_id)

        return collections, books

    # ========================================================================
    # Managed books
    # ========================================================================

    @staticmethod
    def build_managed_book_index(
        calibre_books,
        device_books,
    ):
        managed = {}

        for book_id, book in calibre_books.items():
            device_book = device_books.get(book["uuid"])

            if device_book is None:
                continue

            lpath = str(
                Path("/mnt/us/koreader/books") / Path(device_book["lpath"]).name
            )

            managed[lpath] = {
                "book_id": book_id,
                "uuid": book["uuid"],
                "path": lpath,
                "collections": book["collections"],
            }

        return managed

    # ========================================================================
    # Comparison
    # ========================================================================

    def build_diff(
        self,
        calibre_collections,
        managed_collections,
        calibre_books,
        device_books,
        koreader_state,
    ):
        managed_books = self.build_managed_book_index(
            calibre_books,
            device_books,
        )

        diff = {}

        # Collections explicitly managed by Calibre participate in the diff.
        #
        # A collection remains managed even when it temporarily has no books
        # assigned in Calibre. This information is persisted in
        # calibre-collections.json.
        #
        # Collections that exist only in KOReader and are not listed in the
        # managed collections file remain manual and untouched.
        excluded_collections = self.get_excluded_collections()

        all_collections = (
            set(calibre_collections) | set(managed_collections)
        ) - excluded_collections

        for collection_name in sorted(
            all_collections,
            key=str.casefold,
        ):
            calibre_lpaths = {
                lpath
                for lpath, book in managed_books.items()
                if collection_name in book["collections"]
            }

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
                    "removed": {
                        koreader_files[lpath]["path"] for lpath in removed_lpaths
                    },
                }

        return diff

    # ========================================================================
    # Apply diff to collection.lua
    # ========================================================================

    @staticmethod
    def lua_escape(value):
        return value.replace("\\", "\\\\").replace('"', '\\"')

    def insert_books_into_collection_block(
        self,
        block_lines,
        added_files,
    ):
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

        # Insert before ["settings"].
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
                    (f'{indent}    ["file"] = "{self.lua_escape(path)}",\n'),
                    f'{indent}    ["order"] = {next_order},\n',
                    f"{indent}}},\n",
                ]
            )

            next_index += 1
            next_order += 1

        return block_lines[:settings_index] + new_lines + block_lines[settings_index:]

    def remove_books_from_collection_block(
        self,
        block_lines,
        removed_files,
    ):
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

            # Renumber only the numeric table key:
            #
            #     [3] = {
            #
            # The existing ["order"] value and every other line are preserved
            # exactly as they were.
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
        self,
        collection_name,
        files,
        collection_order,
    ):
        """
        Create a completely new collection.

        Only used when the collection exists in Calibre but does not yet
        exist in KOReader.

        The paths received come directly from the diff and therefore
        already contain the relative path that must be written to
        collection.lua.

        Does not modify any existing collection.
        """

        lines = [
            f'    ["{self.lua_escape(collection_name)}"] = {{\n',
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
                    f'            ["file"] = "{self.lua_escape(path)}",\n',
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
        self,
        lines,
        collections,
        diff,
    ):
        """
        Apply only the membership changes contained in the diff.

        Existing collections:
          - only changed book entries are removed/inserted
          - existing metadata remains untouched

        New collections:
          - are created only when they exist in Calibre but not in KOReader
          - their books come directly from the resolved diff
          - their settings.order is assigned after the highest existing
            collection order

        Empty manual KOReader collections are never removed.
        """

        if not diff:
            return list(lines)

        # --------------------------------------------------------------------
        # Create modified blocks only for EXISTING collections.
        # --------------------------------------------------------------------

        modified_blocks = {}

        for collection_name, changes in diff.items():
            if collection_name not in collections:
                continue

            collection_data = collections[collection_name]

            block_lines = lines[collection_data["start"] : collection_data["end"] + 1]

            block_lines = self.remove_books_from_collection_block(
                block_lines,
                changes["removed"],
            )

            block_lines = self.insert_books_into_collection_block(
                block_lines,
                changes["added"],
            )

            modified_blocks[collection_name] = block_lines

        # --------------------------------------------------------------------
        # Rebuild the existing file.
        #
        # Collections that are not modified are copied verbatim.
        # --------------------------------------------------------------------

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
                # Copy the original collection block verbatim.
                output.extend(
                    lines[collection_data["start"] : collection_data["end"] + 1]
                )

            index = collection_data["end"] + 1

        # --------------------------------------------------------------------
        # Create NEW collections.
        #
        # These are collections present in Calibre but absent from KOReader.
        #
        # IMPORTANT:
        # We only create them if the diff actually contains added books.
        # Existing KOReader collections, including empty manual collections,
        # are never removed.
        # --------------------------------------------------------------------

        new_collections = [
            collection_name
            for collection_name in diff
            if collection_name not in collections and diff[collection_name]["added"]
        ]

        if not new_collections:
            return output

        # --------------------------------------------------------------------
        # Find the highest existing collection settings.order.
        #
        # Existing orders are never modified.
        # --------------------------------------------------------------------

        existing_orders = []

        for collection_data in collections.values():
            settings_order = collection_data.get("settings_order")

            if settings_order is not None:
                existing_orders.append(settings_order)

        next_collection_order = max(existing_orders) + 1 if existing_orders else 1

        # --------------------------------------------------------------------
        # Find the final closing brace of the root table.
        #
        # New collections are inserted immediately before it.
        # --------------------------------------------------------------------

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

        # --------------------------------------------------------------------
        # Build all new collection blocks.
        # --------------------------------------------------------------------

        new_blocks = []

        for collection_name in sorted(
            new_collections,
            key=str.casefold,
        ):
            changes = diff[collection_name]

            new_blocks.extend(
                self.create_collection_block(
                    collection_name,
                    changes["added"],
                    next_collection_order,
                )
            )

            next_collection_order += 1

        # --------------------------------------------------------------------
        # Insert the new collections immediately before the final root '}'
        # --------------------------------------------------------------------

        output[closing_index:closing_index] = new_blocks

        return output

    # ========================================================================
    # Output
    # ========================================================================

    @staticmethod
    def format_diff(diff):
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

    # Detect first installation
    @staticmethod
    def has_calibre_collections_column(db):
        return "#koreader_collections" in db.field_metadata

    # ========================================================================
    # Initialization
    # ========================================================================

    # Create corresponding column in calibre
    @staticmethod
    def create_calibre_collections_column(db):
        db.create_custom_column(
            label="koreader_collections",
            name="KOReader Collections",
            datatype="text",
            is_multiple=True,
            editable=True,
            display={},
        )

    def build_initial_calibre_collections(
        self,
        collections,
        calibre_books,
        device_books,
    ):
        excluded_collections = self.get_excluded_collections()

        device_lpath_to_uuid = {
            str(Path(data["lpath"]).resolve()): uuid
            for uuid, data in device_books.items()
        }

        calibre_uuid_to_book_id = {
            book["uuid"]: book_id for book_id, book in calibre_books.items()
        }

        result = {}

        for collection_name, collection_data in collections.items():
            if collection_name in excluded_collections:
                continue
            for relative_path in collection_data["files"]:
                filename = Path(relative_path).name

                matching_uuid = None

                for device_lpath, uuid in device_lpath_to_uuid.items():
                    if Path(device_lpath).name == filename:
                        matching_uuid = uuid
                        break

                if matching_uuid is None:
                    continue

                book_id = calibre_uuid_to_book_id.get(
                    matching_uuid,
                )

                if book_id is None:
                    continue

                result.setdefault(
                    book_id,
                    set(),
                ).add(collection_name)

        return result

    def create_calibre_collections(
        self,
        db,
    ):
        print(
            "FIRST INSTALLATION: creating #koreader_collections...",
            flush=True,
        )

        self.create_calibre_collections_column(
            db,
        )

    def initialize_calibre_collection_values(
        self,
        db,
        collections,
        calibre_books,
        device_books,
    ):
        print(
            "INITIALIZING #koreader_collections FROM collection.lua...",
            flush=True,
        )

        initial_values = self.build_initial_calibre_collections(
            collections,
            calibre_books,
            device_books,
        )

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

        print(
            "INITIAL #koreader_collections VALUES:",
            len(initial_values),
            flush=True,
        )

        return initial_values

    def get_koreader_device(self):
        device = self.gui.device_manager.connected_device

        if device is None:
            return None

        if not isinstance(device, SMART_DEVICE_APP):
            return None

        return device

    # ========================================================================
    # Entry point
    # ========================================================================

    def sync_collections(self):

        device = self.get_koreader_device()

        if device is None:
            error_dialog(
                self.gui,
                "KOReader Collections",
                "KOReader is not connected.",
                show=True,
            )
            return

        try:
            print()
            print("=" * 80)
            print("KOReader COLLECTION SYNC")
            print("=" * 80)

            # ------------------------------------------------------------
            # Device
            # ------------------------------------------------------------

            device_books = self.build_device_book_index()

            # ------------------------------------------------------------
            # Calibre
            # ------------------------------------------------------------

            calibre_collections, calibre_books = self.build_calibre_state()

            db = self.gui.current_db.new_api

            first_installation = not self.has_calibre_collections_column(
                db,
            )

            # ------------------------------------------------------------
            # KOReader
            # ------------------------------------------------------------

            collection_text = self.read_collection_file(
                device,
            )

            collection_lines, collections = self.parse_collection_file(
                collection_text,
            )

            koreader_state = self.build_koreader_state(
                collections,
            )

            # ------------------------------------------------------------
            # First installation: phase 1
            # ------------------------------------------------------------

            if first_installation:
                print()
                print(
                    "FIRST INSTALLATION DETECTED: PHASE 1",
                    flush=True,
                )

                self.get_managed_collections(
                    device,
                    collections.keys(),
                )

                self.create_calibre_collections(
                    db,
                )

                info_dialog(
                    self.gui,
                    "KOReader Collections",
                    (
                        "First installation phase 1 completed.\n\n"
                        "calibre-collections.json has been created "
                        "with the managed KOReader collections.\n\n"
                        "#koreader_collections has been created.\n\n"
                        "Restart Calibre completely, reconnect the device, "
                        "and run the plugin again to complete initialization."
                    ),
                    show=True,
                )

                return

            # ------------------------------------------------------------
            # Managed collections
            # ------------------------------------------------------------

            managed_data = self.get_managed_collections(
                device,
                calibre_collections,
            )

            managed_collections = managed_data["collections"]

            # ------------------------------------------------------------
            # First installation: phase 2
            # ------------------------------------------------------------

            if not managed_data["calibre_initialized"]:
                print()
                print(
                    "FIRST INSTALLATION DETECTED: PHASE 2",
                    flush=True,
                )

                self.initialize_calibre_collection_values(
                    db,
                    collections,
                    calibre_books,
                    device_books,
                )

                self.write_managed_collections_file(
                    device,
                    managed_collections,
                    True,
                )

                info_dialog(
                    self.gui,
                    "KOReader Collections",
                    (
                        "First installation completed successfully.\n\n"
                        "#koreader_collections has been initialized "
                        "from collection.lua.\n\n"
                        "calibre-collections.json has been marked "
                        "as initialized."
                    ),
                    show=True,
                )

                return

            # ------------------------------------------------------------
            # Diff
            # ------------------------------------------------------------

            diff = self.build_diff(
                calibre_collections,
                managed_collections,
                calibre_books,
                device_books,
                koreader_state,
            )

            print(
                self.format_diff(diff),
                flush=True,
            )

            # ------------------------------------------------------------
            # Apply diff in memory.
            # ------------------------------------------------------------

            new_lines = self.apply_diff(
                collection_lines,
                collections,
                diff,
            )

            # ------------------------------------------------------------
            # Save the generated content to a local file for inspection.
            #
            # This is only a diagnostic copy. It is not used for the
            # synchronization itself.
            # ------------------------------------------------------------

            generated_path = Path(
                "/tmp/collection.lua.generated",
            )

            generated_path.write_text(
                "".join(new_lines),
                encoding="utf-8",
            )

            # ------------------------------------------------------------
            # Write collection.lua only when there are actual changes.
            #
            # The generated content has already been built entirely in
            # memory. Existing collection blocks are preserved verbatim
            # except for the explicitly added/removed book entries.
            # ------------------------------------------------------------

            if diff:
                print()
                print("WRITING COLLECTION.LUA...", flush=True)

                self.write_collection_file(
                    device,
                    new_lines,
                )

                print(
                    "COLLECTION.LUA WRITTEN SUCCESSFULLY",
                    flush=True,
                )

                # --------------------------------------------------------
                # Persist the set of collections managed by Calibre.
                #
                # This is done only after collection.lua was successfully
                # written. If this operation fails, the collection changes
                # have already been applied to the device, but the next
                # synchronization can recover because Calibre's collection
                # column still identifies the collection.
                # --------------------------------------------------------

                excluded_collections = self.get_excluded_collections()

                updated_managed_collections = (
                    set(managed_collections) | set(calibre_collections)
                ) - excluded_collections

                self.write_managed_collections_file(
                    device,
                    updated_managed_collections,
                    True,
                )

                print(
                    "MANAGED COLLECTIONS WRITTEN SUCCESSFULLY:",
                    len(updated_managed_collections),
                    flush=True,
                )

            else:
                print(
                    "NO CHANGES TO WRITE",
                    flush=True,
                )

            info_dialog(
                self.gui,
                "KOReader Collections",
                self.format_diff(diff),
                show=True,
            )

        except Exception as e:  # noqa: BLE001
            print()
            print("=" * 80)
            print("KOReader COLLECTION SYNC FAILED")
            print("=" * 80)

            print(
                f"{type(e).__name__}: {e}",
            )

            import traceback

            traceback.print_exc()

            error_dialog(
                self.gui,
                "KOReader Collections",
                (f"KOReader COLLECTION SYNC FAILED\n\n{type(e).__name__}: {e}"),
                show=True,
            )

    def library_changed(self, db):
        _ = db

    def location_selected(self, loc):
        _ = loc

    def shutting_down(self):
        pass
