from calibre.gui2 import error_dialog, info_dialog
from calibre.gui2.actions import InterfaceAction
from calibre.gui2.device import device_signals

from .calibre_state import (
    build_calibre_state,
    create_collection_column,
    has_collection_column,
    initialize_collection_values,
)
from .collection_grid import GridBook
from .collection_grid_dialog import CollectionGridDialog
from .collection_parser import parse_collection_file
from .collection_writer import apply_diff
from .config import (
    get_collection_column_name,
    get_excluded_collections,
    is_collection_column_created,
    mark_collection_column_created,
    reset_collection_column_created,
)
from .debug import debug_print, is_debug_enabled
from .device import (
    COLLECTION_PATH,
    MANAGED_COLLECTIONS_PATH,
    backup_collection_file,
    build_device_book_index,
    get_koreader_device,
    read_text_file,
    restore_collection_backup,
    write_text_file,
)
from .managed_collections import (
    get_managed_collections,
    read_managed_collections_file,
    write_managed_collections_file,
)
from .output import format_diff
from .sync_state import (
    build_diff,
    build_koreader_state,
)


class KOReaderCollections(InterfaceAction):
    name = "KOReader Collections"
    action_add_menu = True

    action_spec = (
        "KOReader Collections",
        None,
        "Synchronize KOReader collections",
        None,
    )

    def genesis(self) -> None:
        self.qaction.setIcon(
            # get_icons is injected into plugin modules by Calibre's ZIP plugin loader.
            get_icons(  # noqa: F821  # pyright: ignore[reportUndefinedVariable]
                "images/icon.png",
                "KOReader Collections",
            ),
        )

        self.qaction.triggered.connect(
            self.sync_collections,
        )

        device_signals.device_connection_changed.connect(
            self._device_connection_changed,
        )

        self._device_connection_changed(
            self.gui.device_connected,
        )

        menu = self.qaction.menu()

        if menu is None:
            return

        self.create_menu_action(
            menu,
            "open_collection_grid",
            "Edit collections",
            triggered=self.open_collection_grid,
        )

    def _device_connection_changed(
        self,
        connected: bool,
    ) -> None:
        device = None

        if connected:
            device = get_koreader_device(
                self.gui.device_manager.connected_device,
            )

        self.qaction.setVisible(
            device is not None,
        )

    def open_collection_grid(self) -> None:
        db = self.gui.current_db.new_api

        _calibre_collections, calibre_books = build_calibre_state(
            db,
        )

        books: list[GridBook] = []

        for book_id, book in calibre_books.items():
            metadata = db.get_metadata(
                book_id,
                get_cover=False,
                get_user_categories=False,
                cover_as_data=False,
            )

            authors = getattr(
                metadata,
                "authors",
                "",
            )

            if isinstance(authors, (tuple, list)):
                author_text = ", ".join(str(author) for author in authors)
            else:
                author_text = str(authors)

            title = str(
                getattr(
                    metadata,
                    "title",
                    "",
                )
            )

            books.append(
                GridBook(
                    book_id=book_id,
                    title=title,
                    authors=author_text,
                    collections=frozenset(
                        book["collections"],
                    ),
                )
            )

        dialog = CollectionGridDialog(
            books,
            set(
                _calibre_collections.keys(),
            ),
            self._apply_grid_values,
            parent=self.gui,
        )

        dialog.exec()

    def _apply_grid_values(
        self,
        values: dict[int, tuple[str, ...]],
    ) -> None:
        db = self.gui.current_db.new_api

        if not values:
            return

        db.set_field(
            "#koreader_collections",
            values,
            allow_case_change=False,
        )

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

            collection_column_exists = has_collection_column(
                db,
            )

            collection_column_created = is_collection_column_created()

            if collection_column_exists and not collection_column_created:
                legacy_managed_data = read_managed_collections_file(
                    device,
                    MANAGED_COLLECTIONS_PATH,
                )

                if legacy_managed_data is not None:
                    mark_collection_column_created()
                    collection_column_created = True
                else:
                    error_dialog(
                        self.gui,
                        "KOReader Collections",
                        (
                            "A custom column with lookup name "
                            '"#koreader_collections" already exists.\n\n'
                            "KOReader Collections cannot safely use it "
                            "because it may belong to another plugin or "
                            "to your Calibre configuration.\n\n"
                            "Please rename or remove the existing column "
                            "before continuing."
                        ),
                        show=True,
                    )
                    return

            if not collection_column_exists and collection_column_created:
                managed_data = read_managed_collections_file(
                    device,
                    MANAGED_COLLECTIONS_PATH,
                )

                if managed_data is None:
                    # The Calibre column and the device-side managed state
                    # are both absent. Treat this as a fresh installation.
                    reset_collection_column_created()
                    collection_column_created = False
                else:
                    error_dialog(
                        self.gui,
                        "KOReader Collections",
                        (
                            'The "#koreader_collections" column previously '
                            "created by KOReader Collections is missing.\n\n"
                            "Please restore the column before continuing."
                        ),
                        show=True,
                    )
                    return

            first_installation = not collection_column_created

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
                    get_collection_column_name(),
                )

                mark_collection_column_created()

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

                initial_values = initialize_collection_values(
                    db,
                    collections,
                    calibre_books,
                    device_books,
                    excluded_collections,
                )

                if not initial_values:
                    info_dialog(
                        self.gui,
                        "KOReader Collections",
                        (
                            "First installation phase 2 did not initialize "
                            "any Calibre books.\n\n"
                            "The managed collections file has NOT been "
                            "marked as initialized.\n\n"
                            "Check that Calibre is using the correct library "
                            "and run the plugin again."
                        ),
                        show=True,
                    )
                    return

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

                try:
                    write_text_file(
                        device,
                        COLLECTION_PATH,
                        "".join(new_lines),
                    )
                except Exception:
                    debug_print(
                        "COLLECTION.LUA VERIFICATION FAILED; RESTORING BACKUP",
                        flush=True,
                    )

                    restore_collection_backup(
                        device,
                    )

                    debug_print(
                        "COLLECTION.LUA RESTORED FROM BACKUP",
                        flush=True,
                    )

                    raise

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
