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
        apply_callback: Callable[
            [dict[int, tuple[str, ...]]],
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
        )

        self._book_query = ""
        self._collection_query = ""

        self._current_book_page = 0
        self._current_collection_page = 0

        self._books_per_page = 10
        self._collections_per_page = 6

        self._book_page_label = QLabel()
        self._collection_page_label = QLabel()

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

        self.new_collection_button = QPushButton(
            "+ New collection",
        )

        self.new_collection_button.clicked.connect(
            self._create_collection,
        )

        main_layout.addWidget(
            self.new_collection_button,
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
            "Cancel",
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
    # Collection creation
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
            self.state.add_collection(
                collection_name,
            )
        except ValueError as error:
            QMessageBox.warning(
                self,
                "Cannot create collection",
                str(error),
            )

            return

        self._current_collection_page = 0
        self._refresh_grid()

    # ========================================================================
    # Grid
    # ========================================================================

    def _refresh_grid(self) -> None:
        self._clear_grid()

        self.books_count_label.setText(
            f"Books ({len(self.state.books)})",
        )

        self.collections_count_label.setText(
            f"Collections ({len(self.state.collections)})",
        )

        books = filter_books(
            self.state.books,
            self._book_query,
        )

        collections = filter_collections(
            list(self.state.collections),
            self._collection_query,
        )

        book_page = self._get_page(
            books,
            self._current_book_page,
            self._books_per_page,
        )

        collection_page = self._get_page(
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

    def _clear_grid(self) -> None:
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)

            widget = item.widget()

            if widget is not None:
                widget.deleteLater()

    @staticmethod
    def _get_page(
        items,
        page: int,
        page_size: int,
    ):
        start = page * page_size
        end = start + page_size

        return items[start:end]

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
            label = QLabel(
                f"<b>{collection_name}</b>",
            )

            label.setWordWrap(
                True,
            )

            self.grid_layout.addWidget(
                label,
                0,
                column,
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
                f"<b>{book.title}</b><br>{book.authors}",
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
                    ),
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
    def _previous_book_page(self) -> None:
        books = filter_books(
            self.state.books,
            self._book_query,
        )

        page_count = self._page_count(
            len(books),
            self._books_per_page,
        )

        if page_count == 0:
            return

        if self._current_book_page == 0:
            self._current_book_page = page_count - 1
        else:
            self._current_book_page -= 1

        self._refresh_grid()

    def _next_book_page(self) -> None:
        books = filter_books(
            self.state.books,
            self._book_query,
        )

        page_count = self._page_count(
            len(books),
            self._books_per_page,
        )

        if page_count == 0:
            return

        if self._current_book_page == page_count - 1:
            self._current_book_page = 0
        else:
            self._current_book_page += 1

        self._refresh_grid()

    def _previous_collection_page(self) -> None:
        collections = filter_collections(
            list(self.state.collections),
            self._collection_query,
        )

        page_count = self._page_count(
            len(collections),
            self._collections_per_page,
        )

        if page_count == 0:
            return

        if self._current_collection_page == 0:
            self._current_collection_page = page_count - 1
        else:
            self._current_collection_page -= 1

        self._refresh_grid()

    def _next_collection_page(self) -> None:
        collections = filter_collections(
            list(self.state.collections),
            self._collection_query,
        )

        page_count = self._page_count(
            len(collections),
            self._collections_per_page,
        )

        if page_count == 0:
            return

        if self._current_collection_page == page_count - 1:
            self._current_collection_page = 0
        else:
            self._current_collection_page += 1

        self._refresh_grid()

    def _update_navigation(
        self,
        book_count: int,
        collection_count: int,
    ) -> None:
        book_pages = self._page_count(
            book_count,
            self._books_per_page,
        )

        collection_pages = self._page_count(
            collection_count,
            self._collections_per_page,
        )

        self._previous_book_page_enabled = book_pages > 1

        self._next_book_page_enabled = book_pages > 1

        self.previous_books_button.setEnabled(
            self._previous_book_page_enabled,
        )

        self.next_books_button.setEnabled(
            self._next_book_page_enabled,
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
    def _page_count(
        item_count: int,
        page_size: int,
    ) -> int:
        if item_count == 0:
            return 0

        return (item_count + page_size - 1) // page_size

    @staticmethod
    def _page_text(
        current_page: int,
        page_count: int,
    ) -> str:
        if page_count == 0:
            return "0 / 0"

        return f"{current_page + 1} / {page_count}"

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

    def _apply_changes(self) -> None:
        try:
            self.state.remove_unused_pending_collections()

            values = self.state.build_calibre_values()

            if values:
                self._apply_callback(
                    values,
                )

            self.state.commit()

        except Exception as error:  # noqa: BLE001
            QMessageBox.critical(
                self,
                "Could not apply changes",
                str(error),
            )

            return

        self._refresh_grid()

    def reject(self) -> None:
        self.state.cancel_changes()
        super().reject()
