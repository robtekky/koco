import importlib
import sys
import types
import unittest
from unittest.mock import patch


def _install_qt_stubs():
    qt = types.ModuleType("qt")
    qt.__path__ = []

    qt_core = types.ModuleType("qt.core")

    class Signal:
        def __init__(self):
            self.callbacks = []

        def connect(self, callback):
            self.callbacks.append(callback)

        def emit(self, *args):
            for callback in self.callbacks:
                callback(*args)

    class QWidget:
        def __init__(self, *args, **kwargs):
            self._layout = None

        def setLayout(self, layout):
            self._layout = layout

        def deleteLater(self):
            pass

    class QDialog(QWidget):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.result = None

        def setWindowTitle(self, title):
            self.window_title = title

        def resize(self, width, height):
            self.size = (width, height)

        def reject(self):
            self.result = "rejected"

    class QLineEdit(QWidget):
        def __init__(self, text=""):
            super().__init__()
            self._text = text
            self.textChanged = Signal()

        def text(self):
            return self._text

        def setText(self, text):
            self._text = text
            self.textChanged.emit(text)

        def setPlaceholderText(self, text):
            self.placeholder_text = text

    class QPushButton(QWidget):
        def __init__(self, text=""):
            super().__init__()
            self.text_value = text
            self.clicked = Signal()
            self.checked = False
            self.enabled = True

        def setCheckable(self, value):
            self.checkable = value

        def setChecked(self, value):
            self.checked = value

        def isChecked(self):
            return self.checked

        def setText(self, text):
            self.text_value = text

        def setMinimumSize(self, width, height):
            self.minimum_size = (width, height)

        def setEnabled(self, value):
            self.enabled = value

    class QLabel(QWidget):
        def __init__(self, text=""):
            super().__init__()
            self.text_value = text

        def setText(self, text):
            self.text_value = text

        def text(self):
            return self.text_value

        def setWordWrap(self, value):
            self.word_wrap = value

    class LayoutItem:
        def __init__(self, widget):
            self._widget = widget

        def widget(self):
            return self._widget

    class QGridLayout:
        def __init__(self):
            self.items = []

        def addWidget(self, widget, *args):
            self.items.append(LayoutItem(widget))

        def count(self):
            return len(self.items)

        def takeAt(self, index):
            return self.items.pop(index)

    class QHBoxLayout:
        def __init__(self):
            self.items = []

        def addWidget(self, widget):
            self.items.append(widget)

        def addLayout(self, layout):
            self.items.append(layout)

        def addStretch(self):
            self.items.append(None)

    class QVBoxLayout(QHBoxLayout):
        pass

    class QScrollArea(QWidget):
        def setWidgetResizable(self, value):
            self.widget_resizable = value

        def setWidget(self, widget):
            self.widget = widget

    class QMessageBox:
        Yes = 16384
        No = 65536
        question_response = Yes

        @classmethod
        def warning(cls, *args):
            pass

        @classmethod
        def critical(cls, *args):
            pass

        @classmethod
        def question(cls, *args):
            return cls.question_response

    class QInputDialog:
        response = ("", False)

        @classmethod
        def getText(cls, *args, **kwargs):
            return cls.response

    qt_core.QDialog = QDialog
    qt_core.QGridLayout = QGridLayout
    qt_core.QHBoxLayout = QHBoxLayout
    qt_core.QInputDialog = QInputDialog
    qt_core.QLabel = QLabel
    qt_core.QLineEdit = QLineEdit
    qt_core.QMessageBox = QMessageBox
    qt_core.QPushButton = QPushButton
    qt_core.QScrollArea = QScrollArea
    qt_core.QVBoxLayout = QVBoxLayout
    qt_core.QWidget = QWidget

    sys.modules["qt"] = qt
    sys.modules["qt.core"] = qt_core


_install_qt_stubs()


from calibre_plugins.koreader_collections import collection_grid_dialog
from calibre_plugins.koreader_collections.collection_grid import (
    GridBook,
)

collection_grid_dialog = importlib.reload(
    collection_grid_dialog,
)

CollectionGridDialog = collection_grid_dialog.CollectionGridDialog


class TestCollectionGridDialog(unittest.TestCase):
    def setUp(self):
        self.books = [
            GridBook(
                book_id=1,
                title="El Hobbit",
                authors="J. R. R. Tolkien",
                collections=frozenset({"Fantasía"}),
            ),
            GridBook(
                book_id=2,
                title="Fundación",
                authors="Isaac Asimov",
                collections=frozenset(),
            ),
            GridBook(
                book_id=3,
                title="Historia de Roma",
                authors="Autor",
                collections=frozenset({"Historia"}),
            ),
        ]

        self.collections = {
            "Fantasía",
            "Historia",
        }

        self.apply_callback = unittest.mock.Mock()

    def test_creates_dialog_with_expected_title_and_size(self):
        dialog = CollectionGridDialog(
            self.books,
            self.collections,
            set(),
            self.apply_callback,
        )

        self.assertEqual(
            dialog.window_title,
            "KOReader Collections",
        )

        self.assertEqual(
            dialog.size,
            (1200, 800),
        )

    def test_initial_state_has_no_pending_changes(self):
        dialog = CollectionGridDialog(
            self.books,
            self.collections,
            set(),
            self.apply_callback,
        )

        self.assertEqual(
            dialog.pending_label.text(),
            "No pending changes",
        )

        self.assertFalse(
            dialog.apply_button.enabled,
        )

    def test_selecting_collection_sorts_matching_books_first(self):
        books = [
            GridBook(
                book_id=1,
                title="El Hobbit",
                authors="J. R. R. Tolkien",
                collections=frozenset({"Fantasía"}),
            ),
            GridBook(
                book_id=2,
                title="Fundación",
                authors="Isaac Asimov",
                collections=frozenset(),
            ),
            GridBook(
                book_id=3,
                title="Historia de Roma",
                authors="Autor",
                collections=frozenset({"Historia"}),
            ),
            GridBook(
                book_id=4,
                title="SPQR",
                authors="Mary Beard",
                collections=frozenset({"Historia"}),
            ),
        ]

        dialog = CollectionGridDialog(
            books,
            self.collections,
            set(),
            self.apply_callback,
        )

        dialog._collection_selected(
            "Historia",
            True,
        )

        title_labels = [
            item.widget()
            for item in dialog.grid_layout.items
            if getattr(item.widget(), "text_value", "") != "<b>Book</b>"
            and getattr(item.widget(), "text_value", "").startswith("<b>")
        ]

        self.assertEqual(
            [label.text_value for label in title_labels],
            [
                "<b>Historia de Roma</b><br>Autor",
                "<b>SPQR</b><br>Mary Beard",
                "<b>El Hobbit</b><br>J. R. R. Tolkien",
                "<b>Fundación</b><br>Isaac Asimov",
            ],
        )

        dialog._collection_selected(
            "Historia",
            False,
        )

        title_labels = [
            item.widget()
            for item in dialog.grid_layout.items
            if getattr(item.widget(), "text_value", "") != "<b>Book</b>"
            and getattr(item.widget(), "text_value", "").startswith("<b>")
        ]

        self.assertEqual(
            [label.text_value for label in title_labels],
            [
                "<b>El Hobbit</b><br>J. R. R. Tolkien",
                "<b>Fundación</b><br>Isaac Asimov",
                "<b>Historia de Roma</b><br>Autor",
                "<b>SPQR</b><br>Mary Beard",
            ],
        )

    def test_book_filter_resets_page_and_filters_grid(self):
        dialog = CollectionGridDialog(
            self.books,
            self.collections,
            set(),
            self.apply_callback,
        )

        dialog._current_book_page = 2

        dialog.book_filter.setText(
            "hobbit",
        )

        self.assertEqual(
            dialog._current_book_page,
            0,
        )

    def test_collection_filter_resets_page(self):
        dialog = CollectionGridDialog(
            self.books,
            self.collections,
            set(),
            self.apply_callback,
        )

        dialog._current_collection_page = 2

        dialog.collection_filter.setText(
            "hist",
        )

        self.assertEqual(
            dialog._current_collection_page,
            0,
        )

    def test_toggling_membership_updates_pending_status(self):
        dialog = CollectionGridDialog(
            self.books,
            self.collections,
            set(),
            self.apply_callback,
        )

        dialog._membership_changed(
            2,
            "Historia",
            True,
            dialog.grid_layout.items[-1].widget(),
        )

        self.assertEqual(
            dialog.pending_label.text(),
            "1 pending change",
        )

        self.assertTrue(
            dialog.apply_button.enabled,
        )

    def test_apply_writes_current_calibre_values(self):
        dialog = CollectionGridDialog(
            self.books,
            self.collections,
            set(),
            self.apply_callback,
        )

        dialog.state.set_membership(
            2,
            "Historia",
            True,
        )

        dialog._update_pending_status()
        dialog._apply_changes()

        self.apply_callback.assert_called_once_with(
            {
                1: frozenset({"Fantasía"}),
                2: frozenset(),
                3: frozenset({"Historia"}),
            },
            {
                1: {"Fantasía"},
                2: {"Historia"},
                3: {"Historia"},
            },
            {"Fantasía", "Historia"},
            set(),
            set(),
        )

        self.assertFalse(
            dialog.state.has_pending_changes(),
        )

    @patch(
        "calibre_plugins.koreader_collections.collection_grid_dialog.QMessageBox",
    )
    def test_apply_failure_keeps_pending_changes(
        self,
        message_box,
    ):
        self.apply_callback.side_effect = RuntimeError(
            "Database write failed",
        )

        dialog = CollectionGridDialog(
            self.books,
            self.collections,
            set(),
            self.apply_callback,
        )

        dialog.state.set_membership(
            2,
            "Historia",
            True,
        )

        dialog._update_pending_status()
        dialog._apply_changes()

        self.assertTrue(
            dialog.state.has_pending_changes(),
        )

        message_box.critical.assert_called_once()

    def test_cancel_rejects_dialog(self):
        dialog = CollectionGridDialog(
            self.books,
            self.collections,
            set(),
            self.apply_callback,
        )

        dialog.state.set_membership(
            2,
            "Historia",
            True,
        )

        dialog.reject()

        self.assertEqual(
            dialog.result,
            "rejected",
        )

        self.assertFalse(
            dialog.state.has_pending_changes(),
        )

    def test_create_collection_adds_pending_collection(self):
        with patch(
            "qt.core.QInputDialog.getText",
            return_value=(
                "  Ciencia ficción  ",
                True,
            ),
        ):
            dialog = CollectionGridDialog(
                self.books,
                self.collections,
                set(),
                self.apply_callback,
            )

            dialog._create_collection()

        self.assertIn(
            "Ciencia ficción",
            dialog.state.collections,
        )

        self.assertIn(
            "Ciencia ficción",
            dialog.state.new_collections,
        )

    def test_create_collection_empty_name_shows_warning(self):
        with (
            patch(
                "qt.core.QInputDialog.getText",
                return_value=(
                    "   ",
                    True,
                ),
            ),
            patch(
                "calibre_plugins.koreader_collections.collection_grid_dialog.QMessageBox",
            ) as message_box,
        ):
            dialog = CollectionGridDialog(
                self.books,
                self.collections,
                set(),
                self.apply_callback,
            )

            dialog._create_collection()

            message_box.warning.assert_called_once()

    def test_duplicate_collection_shows_warning(self):
        with (
            patch(
                "qt.core.QInputDialog.getText",
                return_value=(
                    " FANTASÍA ",
                    True,
                ),
            ),
            patch(
                "calibre_plugins.koreader_collections.collection_grid_dialog.QMessageBox",
            ) as message_box,
        ):
            dialog = CollectionGridDialog(
                self.books,
                self.collections,
                set(),
                self.apply_callback,
            )

            dialog._create_collection()

            message_box.warning.assert_called_once()

    def test_excluded_collection_header_is_disabled(self):
        dialog = CollectionGridDialog(
            self.books,
            self.collections,
            {"Fantasía"},
            self.apply_callback,
        )

        fantasia_buttons = [
            item.widget()
            for item in dialog.grid_layout.items
            if getattr(item.widget(), "text_value", None) == "Fantasía"
        ]

        self.assertGreater(
            len(fantasia_buttons),
            0,
        )

        self.assertFalse(
            fantasia_buttons[0].enabled,
        )

    def test_excluded_collection_membership_buttons_are_disabled(self):
        dialog = CollectionGridDialog(
            self.books,
            self.collections,
            {"Fantasía"},
            self.apply_callback,
        )

        dialog._clear_grid()

        dialog._draw_headers(
            ["Fantasía"],
        )

        dialog._draw_books(
            self.books,
            ["Fantasía"],
        )

        membership_buttons = [
            item.widget()
            for item in dialog.grid_layout.items
            if getattr(item.widget(), "text_value", None) in {"✔", " "}
        ]

        self.assertEqual(
            len(membership_buttons),
            len(self.books),
        )

        self.assertTrue(
            all(not button.enabled for button in membership_buttons),
        )

    def test_non_excluded_collection_buttons_remain_enabled(self):
        dialog = CollectionGridDialog(
            self.books,
            self.collections,
            {"Fantasía"},
            self.apply_callback,
        )

        historia_buttons = [
            item.widget()
            for item in dialog.grid_layout.items
            if getattr(item.widget(), "text_value", None) == "Historia"
        ]

        self.assertGreater(
            len(historia_buttons),
            0,
        )

        self.assertTrue(
            all(button.enabled for button in historia_buttons),
        )

    def test_book_pagination_cycles_forward_and_backward(self):
        many_books = [
            GridBook(
                book_id=i,
                title=f"Book {i:02d}",
                authors="Author",
                collections=frozenset(),
            )
            for i in range(1, 26)
        ]

        dialog = CollectionGridDialog(
            many_books,
            self.collections,
            set(),
            self.apply_callback,
        )

        # 25 books with page_size=10 -> 3 pages
        self.assertEqual(dialog._book_page_label.text(), "1 / 3")

        dialog._next_book_page()
        self.assertEqual(dialog._current_book_page, 1)
        self.assertEqual(dialog._book_page_label.text(), "2 / 3")

        dialog._next_book_page()
        self.assertEqual(dialog._current_book_page, 2)
        self.assertEqual(dialog._book_page_label.text(), "3 / 3")

        # Wrap around from last page to first
        dialog._next_book_page()
        self.assertEqual(dialog._current_book_page, 0)
        self.assertEqual(dialog._book_page_label.text(), "1 / 3")

        # Wrap around backward from first page to last
        dialog._previous_book_page()
        self.assertEqual(dialog._current_book_page, 2)
        self.assertEqual(dialog._book_page_label.text(), "3 / 3")

        dialog._previous_book_page()
        self.assertEqual(dialog._current_book_page, 1)
        self.assertEqual(dialog._book_page_label.text(), "2 / 3")

    def test_collection_pagination_cycles_forward_and_backward(self):
        many_collections = {f"Collection {i:02d}" for i in range(1, 14)}

        dialog = CollectionGridDialog(
            self.books,
            many_collections,
            set(),
            self.apply_callback,
        )

        # 13 collections with page_size=6 -> 3 pages
        self.assertEqual(dialog._collection_page_label.text(), "1 / 3")

        dialog._next_collection_page()
        self.assertEqual(dialog._current_collection_page, 1)
        self.assertEqual(dialog._collection_page_label.text(), "2 / 3")

        dialog._next_collection_page()
        self.assertEqual(dialog._current_collection_page, 2)
        self.assertEqual(dialog._collection_page_label.text(), "3 / 3")

        # Wrap around forward
        dialog._next_collection_page()
        self.assertEqual(dialog._current_collection_page, 0)

        # Wrap around backward
        dialog._previous_collection_page()
        self.assertEqual(dialog._current_collection_page, 2)

        dialog._previous_collection_page()
        self.assertEqual(dialog._current_collection_page, 1)

    def test_pagination_with_no_matching_items_is_noop(self):
        dialog = CollectionGridDialog(
            self.books,
            self.collections,
            set(),
            self.apply_callback,
        )

        dialog.book_filter.setText("nonexistent-book-xyz")
        dialog.collection_filter.setText("nonexistent-collection-xyz")

        self.assertEqual(dialog._book_page_label.text(), "0 / 0")
        self.assertEqual(dialog._collection_page_label.text(), "0 / 0")

        dialog._next_book_page()
        dialog._previous_book_page()
        dialog._next_collection_page()
        dialog._previous_collection_page()

        self.assertEqual(dialog._current_book_page, 0)
        self.assertEqual(dialog._current_collection_page, 0)

    def test_remove_selected_collection_when_confirmed(self):
        dialog = CollectionGridDialog(
            self.books,
            self.collections,
            set(),
            self.apply_callback,
        )

        dialog._collection_selected("Historia", True)
        self.assertTrue(dialog.remove_collection_button.enabled)

        with patch(
            "calibre_plugins.koreader_collections.collection_grid_dialog.QMessageBox.question",
            return_value=16384,
        ):
            dialog._remove_collection()

        self.assertNotIn("Historia", dialog.state.collections)
        self.assertIsNone(dialog._selected_collection)
        self.assertFalse(dialog.remove_collection_button.enabled)

    def test_create_collection_jumps_to_page_with_new_collection(self):
        many_collections = {f"Collection {i:02d}" for i in range(1, 8)}

        with patch(
            "qt.core.QInputDialog.getText",
            return_value=(
                "Zzz Nueva",
                True,
            ),
        ):
            dialog = CollectionGridDialog(
                self.books,
                many_collections,
                set(),
                self.apply_callback,
            )

            dialog.collection_filter.setText("Collection 01")
            dialog._create_collection()

        # 8 collections total with page_size=6 -> "Zzz Nueva" is index 7 -> page 1 (second page)
        self.assertEqual(dialog._collection_query, "")
        self.assertEqual(dialog._current_collection_page, 1)
        self.assertEqual(dialog._collection_page_label.text(), "2 / 2")

    def test_removing_last_collection_on_page_steps_back_to_previous_page(self):
        seven_collections = {f"Collection {i:02d}" for i in range(1, 8)}

        dialog = CollectionGridDialog(
            self.books,
            seven_collections,
            set(),
            self.apply_callback,
        )

        dialog._next_collection_page()
        self.assertEqual(dialog._current_collection_page, 1)

        dialog._collection_selected("Collection 07", True)
        with patch(
            "calibre_plugins.koreader_collections.collection_grid_dialog.QMessageBox.question",
            return_value=16384,
        ):
            dialog._remove_collection()

        self.assertEqual(dialog._current_collection_page, 0)
        self.assertEqual(dialog._collection_page_label.text(), "1 / 1")


if __name__ == "__main__":
    unittest.main()
