from calibre.gui2 import error_dialog, info_dialog
from calibre.gui2.actions import InterfaceAction

from .calibre_state import (
    build_calibre_state,
    create_collection_column,
    has_collection_column,
    initialize_collection_values,
)
from .collection_parser import parse_collection_file
from .collection_writer import apply_diff
from .config import get_excluded_collections
from .debug import debug_print, is_debug_enabled
from .device import (
    COLLECTION_PATH,
    MANAGED_COLLECTIONS_PATH,
    backup_collection_file,
    build_device_book_index,
    get_koreader_device,
    read_text_file,
    write_text_file,
)
from .managed_collections import (
    get_managed_collections,
    write_managed_collections_file,
)
from .output import format_diff
from .sync_state import (
    build_diff,
    build_koreader_state,
)


class KOReaderCollections(InterfaceAction):
    name = "KOReader Collections"

    action_spec = (
        "KOReader Collections",
        None,
        "Synchronize KOReader collections",
        None,
    )

    def genesis(self) -> None:
        self.qaction.triggered.connect(self.sync_collections)

    # ========================================================================
    # Entry point
    # ========================================================================

    def sync_collections(self) -> None:

        device = get_koreader_device(
            self.gui.device_manager.connected_device,
        )

        if device is None:
            error_dialog(
                self.gui,
                "KOReader Collections",
                "KOReader is not connected.",
                show=True,
            )
            return

        excluded_collections = get_excluded_collections()

        try:
            debug_print()
            debug_print("=" * 80)
            debug_print("KOReader COLLECTION SYNC")
            debug_print("=" * 80)

            # ------------------------------------------------------------
            # Device
            # ------------------------------------------------------------

            device_books = build_device_book_index(
                device,
            )

            # ------------------------------------------------------------
            # Calibre
            # ------------------------------------------------------------

            db = self.gui.current_db.new_api

            calibre_collections, calibre_books = build_calibre_state(
                db,
            )

            first_installation = not has_collection_column(
                db,
            )

            # ------------------------------------------------------------
            # KOReader
            # ------------------------------------------------------------

            collection_text = read_text_file(
                device,
                COLLECTION_PATH,
            )

            collection_lines, collections = parse_collection_file(
                collection_text,
            )

            koreader_state = build_koreader_state(
                collections,
            )

            # ------------------------------------------------------------
            # First installation: phase 1
            # ------------------------------------------------------------

            if first_installation:
                debug_print()
                debug_print(
                    "FIRST INSTALLATION DETECTED: PHASE 1",
                    flush=True,
                )

                get_managed_collections(
                    device,
                    MANAGED_COLLECTIONS_PATH,
                    collections.keys(),
                    excluded_collections,
                )

                create_collection_column(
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

            managed_data = get_managed_collections(
                device,
                MANAGED_COLLECTIONS_PATH,
                calibre_collections,
                excluded_collections,
            )

            managed_collections = managed_data["collections"]

            # ------------------------------------------------------------
            # First installation: phase 2
            # ------------------------------------------------------------

            if not managed_data["calibre_initialized"]:
                debug_print()
                debug_print(
                    "FIRST INSTALLATION DETECTED: PHASE 2",
                    flush=True,
                )

                initialize_collection_values(
                    db,
                    collections,
                    calibre_books,
                    device_books,
                    excluded_collections,
                )

                write_managed_collections_file(
                    device,
                    MANAGED_COLLECTIONS_PATH,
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

            diff = build_diff(
                calibre_collections,
                managed_collections,
                calibre_books,
                device_books,
                koreader_state,
                excluded_collections,
            )

            debug_print(
                format_diff(diff),
                flush=True,
            )

            # ------------------------------------------------------------
            # Apply diff in memory.
            # ------------------------------------------------------------

            new_lines = apply_diff(
                collection_lines,
                collections,
                diff,
            )

            # ------------------------------------------------------------
            # Write collection.lua only when there are actual changes.
            #
            # The generated content has already been built entirely in
            # memory. Existing collection blocks are preserved verbatim
            # except for the explicitly added/removed book entries.
            # ------------------------------------------------------------

            if diff:
                debug_print()
                debug_print("WRITING COLLECTION.LUA...", flush=True)

                backup_collection_file(
                    device,
                )

                write_text_file(
                    device,
                    COLLECTION_PATH,
                    "".join(new_lines),
                )

                debug_print(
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

                updated_managed_collections = (
                    set(managed_collections) | set(calibre_collections)
                ) - excluded_collections

                write_managed_collections_file(
                    device,
                    MANAGED_COLLECTIONS_PATH,
                    updated_managed_collections,
                    True,
                )

                debug_print(
                    "MANAGED COLLECTIONS WRITTEN SUCCESSFULLY:",
                    len(updated_managed_collections),
                    flush=True,
                )

            else:
                debug_print(
                    "NO CHANGES TO WRITE",
                    flush=True,
                )

            info_dialog(
                self.gui,
                "KOReader Collections",
                format_diff(diff),
                show=True,
            )

        except Exception as e:  # noqa: BLE001
            debug_print()
            debug_print("=" * 80)
            debug_print("KOReader COLLECTION SYNC FAILED")
            debug_print("=" * 80)

            debug_print(
                f"{type(e).__name__}: {e}",
            )

            if is_debug_enabled():
                import traceback

                traceback.print_exc()

            error_dialog(
                self.gui,
                "KOReader Collections",
                (f"KOReader COLLECTION SYNC FAILED\n\n{type(e).__name__}: {e}"),
                show=True,
            )

    def library_changed(self, db) -> None:
        _ = db

    def location_selected(self, loc) -> None:
        _ = loc

    def shutting_down(self) -> None:
        pass
