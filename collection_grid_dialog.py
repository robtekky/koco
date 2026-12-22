import html
from collections.abc import Callable

from qt.core import (
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .collection_grid import (
    CollectionGridState,
    GridBook,
    filter_books,
    filter_collections,
    page_count,
    page_items,
)


class CollectionGridDialog(QDialog):
    """
    Visual editor for Calibre collection membership.

    Changes remain in memory until the user presses Apply.
    """

    def __init__(
        self,
        books: list[GridBook],
        collections: set[str],
        excluded_collections: set[str],
        apply_callback: Callable[
            [
                dict[int, frozenset[str]],
                dict[int, set[str]],
                set[str],
                set[str],
                set[str],
            ],
            None,
        ],
        parent=None,
    ) -> None:
        super().__init__(parent)

        self.setWindowTitle(
            "KOReader Collections",
        )

        self.resize(
            1200,
            800,
        )

        self._apply_callback = apply_callback

        self.state = CollectionGridState(
            books,
            collections,
            excluded_collections,
        )

        self._book_query = ""
        self._collection_query = ""

        self._selected_collection: str | None = None

        self._current_book_page = 0
        self._current_collection_page = 0

        self._books_per_page = 10
        self._collections_per_page = 6

        self._book_page_label = QLabel()
        self._collection_page_label = QLabel()

        self._filtered_books: list[GridBook] = []
        self._filtered_collections: list[str] = []

        self._build_ui()
        self._refresh_grid()

    # ========================================================================
    # UI construction
    # ========================================================================

    def _build_ui(self) -> None:
        main_layout = QVBoxLayout()

        self.setLayout(
            main_layout,
        )

        filters_layout = QHBoxLayout()

        books_filter_layout = QVBoxLayout()

        self.books_count_label = QLabel(
            "Books",
        )

        books_filter_layout.addWidget(
            self.books_count_label,
        )

        self.book_filter = QLineEdit()

        self.book_filter.setPlaceholderText(
            "Search title or author...",
        )

        self.book_filter.textChanged.connect(
            self._book_filter_changed,
        )

        books_filter_layout.addWidget(
            self.book_filter,
        )

        collections_filter_layout = QVBoxLayout()

        self.collections_count_label = QLabel(
            "Collections",
        )

        collections_filter_layout.addWidget(
            self.collections_count_label,
        )

        self.collection_filter = QLineEdit()

        self.collection_filter.setPlaceholderText(
            "Search collections...",
        )

        self.collection_filter.textChanged.connect(
            self._collection_filter_changed,
        )

        collections_filter_layout.addWidget(
            self.collection_filter,
        )

        filters_layout.addLayout(
            books_filter_layout,
        )

        filters_layout.addLayout(
            collections_filter_layout,
        )

        main_layout.addLayout(
            filters_layout,
        )

        collections_actions_layout = QHBoxLayout()

        self.new_collection_button = QPushButton(
            "+ New collection",
        )

        self.new_collection_button.clicked.connect(
            self._create_collection,
        )

        collections_actions_layout.addWidget(
            self.new_collection_button,
        )

        self.remove_collection_button = QPushButton(
            "Remove collection",
        )

        self.remove_collection_button.clicked.connect(
            self._remove_collection,
        )

        self.remove_collection_button.setEnabled(
            False,
        )

        collections_actions_layout.addWidget(
            self.remove_collection_button,
        )

        collections_actions_layout.addStretch()

        main_layout.addLayout(
            collections_actions_layout,
        )

        self.scroll_area = QScrollArea()

        self.scroll_area.setWidgetResizable(
            True,
        )

        self.grid_container = QWidget()

        self.grid_layout = QGridLayout()

        self.grid_container.setLayout(
            self.grid_layout,
        )

        self.scroll_area.setWidget(
            self.grid_container,
        )

        main_layout.addWidget(
            self.scroll_area,
        )

        navigation_layout = QHBoxLayout()

        books_navigation_layout = QHBoxLayout()

        self.previous_books_button = QPushButton(
            "‹ Books",
        )

        self.previous_books_button.clicked.connect(
            self._previous_book_page,
        )

        books_navigation_layout.addWidget(
            self.previous_books_button,
        )

        books_navigation_layout.addWidget(
            self._book_page_label,
        )

        books_navigation_layout.addWidget(
            self._make_next_book_button(),
        )

        navigation_layout.addLayout(
            books_navigation_layout,
        )

        navigation_layout.addStretch()

        collections_navigation_layout = QHBoxLayout()

        self.previous_collections_button = QPushButton(
            "‹ Collections",
        )

        self.previous_collections_button.clicked.connect(
            self._previous_collection_page,
        )

        collections_navigation_layout.addWidget(
            self.previous_collections_button,
        )

        collections_navigation_layout.addWidget(
            self._collection_page_label,
        )

        collections_navigation_layout.addWidget(
            self._make_next_collection_button(),
        )

        navigation_layout.addLayout(
            collections_navigation_layout,
        )

        main_layout.addLayout(
            navigation_layout,
        )

        status_layout = QHBoxLayout()

        self.pending_label = QLabel(
            "No pending changes",
        )

        status_layout.addWidget(
            self.pending_label,
        )

        status_layout.addStretch()

        self.cancel_button = QPushButton(
            "Close",
        )

        self.cancel_button.clicked.connect(
            self.reject,
        )

        status_layout.addWidget(
            self.cancel_button,
        )

        self.apply_button = QPushButton(
            "Apply",
        )

        self.apply_button.clicked.connect(
            self._apply_changes,
        )

        status_layout.addWidget(
            self.apply_button,
        )

        main_layout.addLayout(
            status_layout,
        )

    def _make_next_collection_button(self):
        button = QPushButton(
            "Collections ›",
        )

        button.clicked.connect(
            self._next_collection_page,
        )

        self.next_collections_button = button

        return button

    def _make_next_book_button(self):
        button = QPushButton(
            "Books ›",
        )

        button.clicked.connect(
            self._next_book_page,
        )

        self.next_books_button = button

        return button

    # ========================================================================
    # Filtering
    # ========================================================================

    def _book_filter_changed(
        self,
        text: str,
    ) -> None:
        self._book_query = text
        self._current_book_page = 0
        self._refresh_grid()

    def _collection_filter_changed(
        self,
        text: str,
    ) -> None:
        self._collection_query = text
        self._current_collection_page = 0
        self._refresh_grid()

    # ========================================================================
    # Collection creation / removal
    # ========================================================================

    def _create_collection(self) -> None:
        from qt.core import QInputDialog

        collection_name, accepted = QInputDialog.getText(
            self,
            "Create collection",
            "Collection name:",
        )

        if not accepted:
            return

        try:
            added_name = self.state.add_collection(
                collection_name,
            )
        except ValueError as error:
            QMessageBox.warning(
                self,
                "Cannot create collection",
                str(error),
            )

            return

        if self._collection_query:
            self._collection_query = ""
            if hasattr(self.collection_filter, "blockSignals"):
                self.collection_filter.blockSignals(True)
                self.collection_filter.setText("")
                self.collection_filter.blockSignals(False)
            else:
                self.collection_filter.setText("")

        sorted_collections = filter_collections(
            list(self.state.collections),
            "",
        )

        idx = sorted_collections.index(added_name)
        self._current_collection_page = idx // self._collections_per_page

        self._refresh_grid()

    def _remove_collection(self) -> None:
        collection_name = self._selected_collection

        if collection_name is None:
            return

        answer = QMessageBox.question(
            self,
            "Remove collection",
            (f'Are you sure you want to remove the collection "{collection_name}"?'),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )

        if answer != QMessageBox.Yes:
            return

        try:
            self.state.remove_collection(
                collection_name,
            )
        except (KeyError, ValueError) as error:
            QMessageBox.warning(
                self,
                "Cannot remove collection",
                str(error),
            )
            return

        self._selected_collection = None

        self._refresh_grid()

    # ========================================================================
    # Grid
    # ========================================================================

    def _refresh_grid(self) -> None:
        self._clear_grid()

        self.books_count_label.setText(
            f"Books ({self.state.book_count})",
        )

        self.collections_count_label.setText(
            f"Collections ({self.state.collection_count})",
        )

        books = filter_books(
            self.state.books,
            self._book_query,
        )

        collections = filter_collections(
            list(self.state.collections),
            self._collection_query,
        )

        if self._selected_collection not in collections:
            self._selected_collection = None

        if self._selected_collection is not None:
            books = sorted(
                books,
                key=lambda book: self._selected_collection not in book.collections,
            )

        self._filtered_books = books
        self._filtered_collections = collections

        total_book_pages = page_count(len(books), self._books_per_page)
        if total_book_pages == 0:
            self._current_book_page = 0
        elif self._current_book_page >= total_book_pages:
            self._current_book_page = total_book_pages - 1

        total_collection_pages = page_count(
            len(collections), self._collections_per_page
        )
        if total_collection_pages == 0:
            self._current_collection_page = 0
        elif self._current_collection_page >= total_collection_pages:
            self._current_collection_page = total_collection_pages - 1

        book_page = page_items(
            books,
            self._current_book_page,
            self._books_per_page,
        )

        collection_page = page_items(
            collections,
            self._current_collection_page,
            self._collections_per_page,
        )

        self._draw_headers(
            collection_page,
        )

        self._draw_books(
            book_page,
            collection_page,
        )

        self._update_navigation(
            len(books),
            len(collections),
        )

        self._update_pending_status()
        self._update_remove_collection_button()

    def _clear_grid(self) -> None:
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)

            widget = item.widget()

            if widget is not None:
                widget.deleteLater()

    def _draw_headers(
        self,
        collections: list[str],
    ) -> None:
        self.grid_layout.addWidget(
            QLabel("<b>Book</b>"),
            0,
            0,
        )

        for column, collection_name in enumerate(
            collections,
            start=1,
        ):
            button = QPushButton(
                collection_name.replace("&", "&&"),
            )

            button.setCheckable(
                True,
            )

            button.setChecked(
                collection_name == self._selected_collection,
            )

            button.setEnabled(
                collection_name not in self.state.excluded_collections,
            )

            button.clicked.connect(
                lambda checked, collection=collection_name: self._collection_selected(
                    collection,
                    checked,
                )
            )

            button.setMinimumSize(
                50,
                36,
            )

            self.grid_layout.addWidget(
                button,
                0,
                column,
            )

    def _collection_selected(
        self,
        collection_name: str,
        checked: bool,
    ) -> None:
        if checked:
            self._selected_collection = collection_name
        else:
            if self._selected_collection == collection_name:
                self._selected_collection = None

        self._refresh_grid()

    def _update_remove_collection_button(self) -> None:
        self.remove_collection_button.setEnabled(
            self._selected_collection is not None,
        )

    def _draw_books(
        self,
        books: list[GridBook],
        collections: list[str],
    ) -> None:
        for row, book in enumerate(
            books,
            start=1,
        ):
            title_label = QLabel(
                f"<b>{html.escape(book.title)}</b><br>{html.escape(book.authors)}",
            )

            title_label.setWordWrap(
                True,
            )

            self.grid_layout.addWidget(
                title_label,
                row,
                0,
            )

            for column, collection_name in enumerate(
                collections,
                start=1,
            ):
                button = QPushButton()

                button.setCheckable(
                    True,
                )

                button.setEnabled(
                    collection_name not in self.state.excluded_collections,
                )

                button.setChecked(
                    self.state.is_member(
                        book.book_id,
                        collection_name,
                    ),
                )

                button.setText(
                    "✔" if button.isChecked() else " ",
                )

                button.clicked.connect(
                    lambda checked, book_id=book.book_id, collection=collection_name, widget=button: (
                        self._membership_changed(
                            book_id,
                            collection,
                            checked,
                            widget,
                        )
                    )
                )

                button.setMinimumSize(
                    50,
                    36,
                )

                self.grid_layout.addWidget(
                    button,
                    row,
                    column,
                )

    def _membership_changed(
        self,
        book_id: int,
        collection_name: str,
        checked: bool,
        widget,
    ) -> None:
        self.state.set_membership(
            book_id,
            collection_name,
            checked,
        )

        widget.setText(
            "✔" if checked else " ",
        )

        self._update_pending_status()

    # ========================================================================
    # Pagination
    # ========================================================================

    @staticmethod
    def _step_page(
        current_page: int,
        total_pages: int,
        delta: int,
    ) -> int:
        if total_pages <= 0:
            return current_page

        return (current_page + delta) % total_pages

    def _change_book_page(self, delta: int) -> None:
        total_pages = page_count(
            len(self._filtered_books),
            self._books_per_page,
        )

        if total_pages == 0:
            return

        self._current_book_page = self._step_page(
            self._current_book_page,
            total_pages,
            delta,
        )

        self._refresh_grid()

    def _change_collection_page(self, delta: int) -> None:
        total_pages = page_count(
            len(self._filtered_collections),
            self._collections_per_page,
        )

        if total_pages == 0:
            return

        self._current_collection_page = self._step_page(
            self._current_collection_page,
            total_pages,
            delta,
        )

        self._refresh_grid()

    def _previous_book_page(self) -> None:
        self._change_book_page(-1)

    def _next_book_page(self) -> None:
        self._change_book_page(1)

    def _previous_collection_page(self) -> None:
        self._change_collection_page(-1)

    def _next_collection_page(self) -> None:
        self._change_collection_page(1)

    def _update_navigation(
        self,
        book_count: int,
        collection_count: int,
    ) -> None:
        book_pages = page_count(
            book_count,
            self._books_per_page,
        )

        collection_pages = page_count(
            collection_count,
            self._collections_per_page,
        )

        self.previous_books_button.setEnabled(
            book_pages > 1,
        )

        self.next_books_button.setEnabled(
            book_pages > 1,
        )

        self.previous_collections_button.setEnabled(
            collection_pages > 1,
        )

        self.next_collections_button.setEnabled(
            collection_pages > 1,
        )

        self._book_page_label.setText(
            self._page_text(
                self._current_book_page,
                book_pages,
            ),
        )

        self._collection_page_label.setText(
            self._page_text(
                self._current_collection_page,
                collection_pages,
            ),
        )

    @staticmethod
    def _page_text(
        current_page: int,
        page_count_in: int,
    ) -> str:
        if page_count_in == 0:
            return "0 / 0"

        return f"{current_page + 1} / {page_count_in}"

    # ========================================================================
    # Apply / Cancel
    # ========================================================================

    def _update_pending_status(self) -> None:
        change_count = self.state.pending_change_count()

        if change_count == 0:
            self.pending_label.setText(
                "No pending changes",
            )

            self.apply_button.setEnabled(
                False,
            )

            return

        self.pending_label.setText(
            f"{change_count} pending {'change' if change_count == 1 else 'changes'}",
        )

        self.apply_button.setEnabled(
            True,
        )

    def _apply_changes(self):
        try:
            if self.state.has_pending_changes():
                self._apply_callback(
                    *self.state.build_pending_state(),
                )

            self.state.commit()

        except Exception as error:  # noqa: BLE001
            QMessageBox.critical(
                self,
                "KOReader Collections",
                str(error),
            )
            return

        self._refresh_grid()

    def reject(self) -> None:
        self.state.cancel_changes()
        super().reject()
