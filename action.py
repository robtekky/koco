from calibre.gui2 import error_dialog, info_dialog, open_url
from calibre.gui2.actions import InterfaceAction
from calibre.gui2.device import device_signals
from qt.core import QIcon

from .calibre_state import (
    COLLECTION_COLUMN_KEY,
    build_calibre_collections_from_koreader,
    build_calibre_state,
    create_collection_column,
    get_empty_collections,
    has_collection_column,
    is_collection_column_owned,
    set_empty_collections,
)
from .collection_grid import GridBook
from .collection_grid_dialog import CollectionGridDialog
from .config import (
    get_collection_column_name,
    get_excluded_collections,
)
from .device import (
    build_device_book_index,
    get_koreader_device,
)
from .models import CalibreBook, DeviceBook
from .sync_state import (
    build_collection_update_payload,
    build_sync_update,
    rebase_calibre_collections,
)

HELP_URL = "https://github.com/robtekky/koco"


class KOReaderCollections(InterfaceAction):
    name = "KOReader Collections"
    action_add_menu = True

    action_spec = (
        "KOReader Collections",
        None,
        "Synchronize KOReader collections",
        None,
    )

    def __init__(
        self,
        parent,
        site_customization,
    ) -> None:
        super().__init__(
            parent,
            site_customization,
        )

        if hasattr(parent, "current_db"):
            db = parent.current_db.new_api

            if not has_collection_column(db):
                create_collection_column(
                    db,
                    get_collection_column_name(),
                )

    def genesis(self) -> None:
        self.qaction.setIcon(
            # get_icons is injected into plugin modules by Calibre's ZIP plugin loader.
            get_icons(  # noqa: F821  # pyright: ignore[reportUndefinedVariable]
                "images/icon.png",
                "KOReader Collections",
            ),
        )

        self._koreader_base: dict[str, set[int]] | None = None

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
            icon=QIcon.ic("edit_input.png"),
            triggered=self.open_collection_grid,
        )

        self.create_menu_action(
            menu,
            "force_get_collections",
            "Force GET collections",
            icon=QIcon.ic("view-refresh.png"),
            triggered=self.force_get_collections,
        )

        menu.addSeparator()

        self.create_menu_action(
            menu,
            "open_help",
            "Help",
            icon=QIcon.ic("help.png"),
            triggered=self.open_help,
        )

    def _ensure_collection_column(self, db) -> bool:
        column_name = get_collection_column_name()

        if not has_collection_column(db):
            create_collection_column(
                db,
                column_name,
            )

            info_dialog(
                self.gui,
                "Restart needed",
                (
                    "The KOReader Collections custom column has been "
                    "created.<br><br>"
                    "Please restart Calibre before using KOReader "
                    "Collections."
                ),
                show_copy_button=False,
            )

            return False

        if not is_collection_column_owned(
            db,
            column_name,
        ):
            error_dialog(
                self.gui,
                "KOReader Collections",
                (
                    "The KOReader Collections custom column already "
                    "exists, but it was not created by this plugin."
                    "<br><br>"
                    "The plugin cannot use it because doing so could "
                    "overwrite data belonging to another column."
                ),
                show=True,
            )
            return False

        return True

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

        if device is None:
            return

        try:
            self._refresh_koreader_collections(
                device,
            )
        except Exception as e:  # noqa: BLE001
            error_dialog(
                self.gui,
                "KOReader Collections",
                (f"KOReader COLLECTION INIT FAILED\n\n{type(e).__name__}: {e}"),
                show=True,
            )

    def _refresh_koreader_collections(
        self,
        device,
        *,
        force: bool = False,
    ) -> None:
        db = self.gui.current_db.new_api

        # ------------------------------------------------------------
        # Current Calibre state
        # ------------------------------------------------------------

        calibre_collections, calibre_books = build_calibre_state(
            db,
        )

        # ------------------------------------------------------------
        # Current KOReader state
        #
        # GET_COLLECTIONS is the complete current device state.
        # ------------------------------------------------------------

        koreader_collections = self._get_koreader_collections(
            device,
        )

        new_base = build_calibre_collections_from_koreader(
            koreader_collections,
            calibre_books,
        )

        excluded_collections = set(
            get_excluded_collections(),
        )

        # ------------------------------------------------------------
        # Establish/rebase the Calibre desired state.
        # ------------------------------------------------------------

        if force or self._koreader_base is None:
            desired_collections = {
                collection_name: set(book_ids)
                for collection_name, book_ids in new_base.items()
            }
        else:
            desired_collections = rebase_calibre_collections(
                self._koreader_base,
                calibre_collections,
                new_base,
                excluded_collections,
            )

        # ------------------------------------------------------------
        # Excluded collections are never modified by the plugin.
        #
        # Preserve their current Calibre state instead of replacing
        # it with the newly retrieved KOReader state.
        # ------------------------------------------------------------

        for collection_name in excluded_collections:
            if collection_name in calibre_collections:
                desired_collections[collection_name] = set(
                    calibre_collections[collection_name],
                )
            else:
                desired_collections.pop(
                    collection_name,
                    None,
                )

        # ------------------------------------------------------------
        # Write the desired collection memberships to Calibre.
        #
        # Include every Calibre book so memberships removed by the
        # rebase are actually cleared from the custom column.
        # ------------------------------------------------------------

        values_by_book = {book_id: set() for book_id in calibre_books}

        for collection_name, book_ids in desired_collections.items():
            for book_id in book_ids:
                if book_id in values_by_book:
                    values_by_book[book_id].add(
                        collection_name,
                    )

        values = {
            book_id: tuple(
                sorted(
                    collection_names,
                    key=str.casefold,
                ),
            )
            for book_id, collection_names in values_by_book.items()
        }

        db.set_field(
            COLLECTION_COLUMN_KEY,
            values,
            allow_case_change=False,
        )

        # ------------------------------------------------------------
        # Empty collections are represented separately because the
        # custom column can only represent collection membership on
        # books.
        #
        # Excluded empty collections are preserved untouched.
        # ------------------------------------------------------------

        current_empty_collections = get_empty_collections(
            db,
        )

        managed_empty_collections = {
            collection_name
            for collection_name, book_ids in desired_collections.items()
            if collection_name not in excluded_collections and not book_ids
        }

        excluded_empty_collections = current_empty_collections & excluded_collections

        set_empty_collections(
            db,
            managed_empty_collections | excluded_empty_collections,
        )

        # ------------------------------------------------------------
        # The successful GET is now the new KOReader base.
        # ------------------------------------------------------------

        self._koreader_base = new_base

    def force_get_collections(self) -> None:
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

        try:
            self._refresh_koreader_collections(
                device,
                force=True,
            )

            info_dialog(
                self.gui,
                "KOReader Collections",
                "KOReader collections retrieved successfully.",
                show=True,
            )

        except Exception as e:  # noqa: BLE001
            error_dialog(
                self.gui,
                "KOReader Collections",
                (
                    "Could not retrieve KOReader collections.\n\n"
                    f"{type(e).__name__}: {e}"
                ),
                show=True,
            )

    def open_help(self) -> None:
        from qt.core import QUrl

        open_url(QUrl(HELP_URL))

    def open_collection_grid(self) -> None:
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

        try:
            db = self.gui.current_db.new_api

            if not self._ensure_collection_column(db):
                return

            calibre_collections, calibre_books = build_calibre_state(
                db,
            )

            excluded_collections = set(
                get_excluded_collections(),
            )

            device_books = build_device_book_index(
                device,
            )

            koreader_memberships = self._build_grid_memberships(
                calibre_collections,
                calibre_books,
                device_books,
            )

            book_ids = list(calibre_books)

            all_field_for = getattr(db, "all_field_for", None)
            raw_titles = (
                all_field_for("title", book_ids) if callable(all_field_for) else None
            )
            raw_authors = (
                all_field_for("authors", book_ids) if callable(all_field_for) else None
            )

            if isinstance(raw_titles, dict) and isinstance(raw_authors, dict):
                titles_by_id = raw_titles
                authors_by_id = raw_authors
            else:
                titles_by_id = {}
                authors_by_id = {}
                for book_id in book_ids:
                    metadata = db.get_metadata(
                        book_id,
                        get_cover=False,
                        get_user_categories=False,
                        cover_as_data=False,
                    )
                    titles_by_id[book_id] = getattr(metadata, "title", "")
                    authors_by_id[book_id] = getattr(metadata, "authors", "")

            books: list[GridBook] = []

            for book_id in book_ids:
                authors = authors_by_id.get(book_id, "")
                if isinstance(authors, (tuple, list)):
                    author_text = ", ".join(str(author) for author in authors)
                else:
                    author_text = str(authors)

                title = str(titles_by_id.get(book_id, ""))

                books.append(
                    GridBook(
                        book_id=book_id,
                        title=title,
                        authors=author_text,
                        collections=frozenset(
                            koreader_memberships.get(
                                book_id,
                                set(),
                            ),
                        ),
                    )
                )

            def apply_grid_changes(
                _original_memberships: dict[int, frozenset[str]],
                current_memberships: dict[int, set[str]],
                collections: set[str],
                _new_collections: set[str],
                _removed_collections: set[str],
            ) -> None:
                self._apply_grid_values(
                    current_memberships,
                    collections,
                )

            dialog = CollectionGridDialog(
                books,
                set(calibre_collections),
                excluded_collections,
                apply_grid_changes,
                parent=self.gui,
            )

            dialog.exec()
        except Exception as e:  # noqa: BLE001
            error_dialog(
                self.gui,
                "KOReader Collections",
                (f"Could not open KOReader collections.\n\n{type(e).__name__}: {e}"),
                show=True,
            )

    def _apply_grid_values(
        self,
        current_memberships: dict[int, set[str]],
        collections: set[str],
    ) -> None:
        db = self.gui.current_db.new_api

        values = {
            book_id: tuple(
                sorted(
                    memberships,
                    key=str.casefold,
                ),
            )
            for book_id, memberships in current_memberships.items()
        }

        empty_collections = set(collections)

        for memberships in current_memberships.values():
            empty_collections.difference_update(
                memberships,
            )

        db.set_field(
            COLLECTION_COLUMN_KEY,
            values,
            allow_case_change=False,
        )

        set_empty_collections(
            db,
            empty_collections,
        )

    def _get_koreader_collections(
        self,
        device,
    ) -> dict[str, set[str]]:
        response = device._call_client(
            "GET_COLLECTIONS",
            {},
            wait_for_response=True,
        )

        status, data = response

        if status != "OK":
            raise RuntimeError(
                f"GET_COLLECTIONS failed: {response!r}",
            )

        if not isinstance(data, dict):
            raise TypeError(
                "GET_COLLECTIONS returned invalid data.",
            )

        raw_collections = data.get("collections")

        if not isinstance(raw_collections, dict):
            raise TypeError(
                "GET_COLLECTIONS response does not contain "
                "a valid collections mapping.",
            )

        collections: dict[str, set[str]] = {}

        for collection_name, files in raw_collections.items():
            if not isinstance(collection_name, str):
                raise TypeError(
                    "GET_COLLECTIONS returned a non-string collection name.",
                )

            if not isinstance(files, (list, dict)):
                raise TypeError(
                    f"GET_COLLECTIONS returned invalid files for "
                    f"collection {collection_name!r}.",
                )

            collections[collection_name] = set(files)

        return collections

    def _build_grid_memberships(
        self,
        calibre_collections: dict[str, set[int]],
        calibre_books: dict[int, CalibreBook],
        device_books: dict[str, DeviceBook],
    ) -> dict[int, set[str]]:
        memberships: dict[int, set[str]] = {}

        for collection_name, book_ids in calibre_collections.items():
            for book_id in book_ids:
                if book_id not in calibre_books:
                    continue

                device_book = device_books.get(
                    calibre_books[book_id]["uuid"],
                )

                if device_book is None:
                    continue

                memberships.setdefault(
                    book_id,
                    set(),
                ).add(collection_name)

        return memberships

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

        try:
            db = self.gui.current_db.new_api

            if not self._ensure_collection_column(db):
                return

            calibre_collections, calibre_books = build_calibre_state(
                db,
            )

            # ------------------------------------------------------------
            # Device
            # ------------------------------------------------------------

            device_books = build_device_book_index(
                device,
            )

            # ------------------------------------------------------------
            # KOReader
            #
            # GET_COLLECTIONS is the complete current device state.
            # No previous snapshot is consulted.
            # ------------------------------------------------------------

            koreader_collections = self._get_koreader_collections(
                device,
            )

            # ------------------------------------------------------------
            # Build update
            # ------------------------------------------------------------

            update = build_sync_update(
                calibre_collections,
                calibre_books,
                device_books,
                koreader_collections,
                set(get_excluded_collections()),
            )

            if not update:
                info_dialog(
                    self.gui,
                    "KOReader Collections",
                    "No collection changes are needed.",
                    show=True,
                )
                return

            # ------------------------------------------------------------
            # Apply update
            # ------------------------------------------------------------

            protocol_update = build_collection_update_payload(
                update,
            )

            response = device._call_client(
                "UPDATE_COLLECTIONS",
                protocol_update,
                wait_for_response=True,
            )

            if not response or response[0] != "OK":
                raise RuntimeError(
                    f"UPDATE_COLLECTIONS failed: {response!r}",
                )

            self._koreader_base = {
                collection_name: set(book_ids)
                for collection_name, book_ids in calibre_collections.items()
            }

            info_dialog(
                self.gui,
                "KOReader Collections",
                "KOReader collections synchronized successfully.",
                show=True,
            )

        except Exception as e:  # noqa: BLE001
            error_dialog(
                self.gui,
                "KOReader Collections",
                (f"KOReader COLLECTION SYNC FAILED\n\n{type(e).__name__}: {e}"),
                show=True,
            )

    def shutting_down(self) -> None:
        pass
