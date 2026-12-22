import sys
import types
import unittest
from unittest.mock import patch

from calibre_plugins.koreader_collections.calibre_state import (
    COLLECTION_COLUMN_KEY,
)


def _install_calibre_stubs():
    calibre = types.ModuleType("calibre")
    calibre.__path__ = []

    calibre_customize = types.ModuleType("calibre.customize")
    calibre_gui2 = types.ModuleType("calibre.gui2")
    calibre_gui2_actions = types.ModuleType("calibre.gui2.actions")
    calibre_gui2_device = types.ModuleType("calibre.gui2.device")

    class DummySignal:
        def __init__(self):
            self.callback = None

        def connect(self, callback):
            self.callback = callback

        def emit(self, *args, **kwargs):
            if self.callback is not None:
                self.callback(*args, **kwargs)

    class DummyDeviceSignals:
        def __init__(self):
            self.device_connection_changed = DummySignal()

    calibre_gui2_device.device_signals = DummyDeviceSignals()

    calibre_gui2.error_dialog = lambda *_args, **_kwargs: None

    calibre_gui2.info_dialog = lambda *_args, **_kwargs: None

    calibre_gui2.show_restart_warning = lambda *_args, **_kwargs: False

    calibre_gui2.get_icons = lambda *_args, **_kwargs: None

    calibre_gui2.open_url = lambda *_args, **_kwargs: None

    class DummyActionSignal:
        def __init__(self):
            self.callback = None

        def connect(self, callback):
            self.callback = callback

    class DummyQAction:
        def __init__(self):
            self.triggered = DummyActionSignal()
            self.visible = True
            self.icon = None
            self.menu_value = None

        def setIcon(self, icon):
            self.icon = icon

        def setVisible(self, visible):
            self.visible = visible

        def menu(self):
            return self.menu_value

    class InterfaceAction:
        def __init__(self, *args, **kwargs):
            self.qaction = DummyQAction()

        def create_menu_action(self, *args, **kwargs):
            return None

    calibre_gui2_actions.InterfaceAction = InterfaceAction

    calibre_utils = types.ModuleType("calibre.utils")
    calibre_utils.__path__ = []

    calibre_utils_config = types.ModuleType("calibre.utils.config")

    class JSONConfig(dict):
        def __init__(self, *args, **kwargs):
            super().__init__()
            self.defaults = {}

        def __getitem__(self, key):
            if key in self:
                return super().__getitem__(key)

            if key in self.defaults:
                return self.defaults[key]

            raise KeyError(key)

    calibre_utils_config.JSONConfig = JSONConfig

    calibre_constants = types.ModuleType("calibre.constants")
    calibre_constants.DEBUG = False

    qt = types.ModuleType("qt")
    qt.__path__ = []

    qt_core = types.ModuleType("qt.core")

    class QWidget:
        def __init__(self, *args, **kwargs):
            pass

    class DummyQtWidget:
        def __init__(self, *args, **kwargs):
            pass

        def addWidget(self, *args, **kwargs):
            pass

        def addLayout(self, *args, **kwargs):
            pass

        def addItem(self, *args, **kwargs):
            pass

        def clicked(self):
            return self

        def connect(self, *args, **kwargs):
            pass

        def selectedItems(self):
            return []

        def takeItem(self, *args, **kwargs):
            pass

        def row(self, *args, **kwargs):
            return 0

        def count(self):
            return 0

        def item(self, *args, **kwargs):
            return self

        def text(self):
            return ""

    class QInputDialog:
        @staticmethod
        def getText(*args, **kwargs):
            return "", False

    qt_core.QHBoxLayout = DummyQtWidget
    qt_core.QInputDialog = QInputDialog
    qt_core.QLabel = DummyQtWidget
    qt_core.QLineEdit = DummyQtWidget
    qt_core.QListWidget = DummyQtWidget
    qt_core.QPushButton = DummyQtWidget
    qt_core.QVBoxLayout = DummyQtWidget
    qt_core.QWidget = QWidget
    qt_core.QDialog = DummyQtWidget
    qt_core.QGridLayout = DummyQtWidget
    qt_core.QMessageBox = DummyQtWidget
    qt_core.QScrollArea = DummyQtWidget

    class QUrl:
        def __init__(self, url: str = ""):
            self.url = url

    qt_core.QUrl = QUrl

    class QDialogButtonBox:
        class ButtonRole:
            AcceptRole = 0

    class QIcon:
        @staticmethod
        def ic(*_args, **_kwargs):
            return None

    class QTimer:
        @staticmethod
        def singleShot(_msec, callback):
            callback()

    qt_core.QDialogButtonBox = QDialogButtonBox
    qt_core.QIcon = QIcon
    qt_core.QTimer = QTimer

    sys.modules.setdefault("calibre", calibre)
    sys.modules.setdefault("calibre.customize", calibre_customize)
    sys.modules.setdefault("calibre.gui2", calibre_gui2)
    sys.modules.setdefault("calibre.gui2.actions", calibre_gui2_actions)
    sys.modules.setdefault("calibre.utils", calibre_utils)
    sys.modules.setdefault(
        "calibre.gui2.device",
        calibre_gui2_device,
    )
    sys.modules.setdefault("calibre.utils.config", calibre_utils_config)
    sys.modules.setdefault("calibre.constants", calibre_constants)
    sys.modules["qt"] = qt
    sys.modules["qt.core"] = qt_core


_install_calibre_stubs()


from calibre_plugins.koreader_collections.action import KOReaderCollections


class TestSyncCollections(unittest.TestCase):
    @patch(
        "calibre_plugins.koreader_collections.action.KOReaderCollections._ensure_collection_column",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_device_book_index",
        return_value={
            "uuid-1": {
                "lpath": "El Hobbit.epub",
                "book": object(),
            },
            "uuid-2": {
                "lpath": "Historia.epub",
                "book": object(),
            },
        },
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.CollectionGridDialog",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_calibre_state",
        return_value=(
            {
                "Fantasía": {1},
                "Historia": {2},
            },
            {
                1: {
                    "id": 1,
                    "uuid": "uuid-1",
                    "collections": {"Fantasía"},
                },
                2: {
                    "id": 2,
                    "uuid": "uuid-2",
                    "collections": {"Historia"},
                },
            },
        ),
    )
    def test_open_collection_grid_uses_calibre_state(
        self,
        build_calibre_state,
        collection_grid_dialog,
        get_koreader_device,
        build_device_book_index,
        ensure_collection_column,
    ):
        class Metadata:
            title = "El Hobbit"
            authors = ("J. R. R. Tolkien",)

        db = types.SimpleNamespace(
            get_metadata=lambda *_args, **_kwargs: Metadata(),
        )

        gui = types.SimpleNamespace(
            current_db=types.SimpleNamespace(
                new_api=db,
            ),
            device_manager=types.SimpleNamespace(
                connected_device=object(),
            ),
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui

        plugin._apply_grid_values = unittest.mock.Mock()
        plugin._send_grid_update = unittest.mock.Mock()

        dialog = types.SimpleNamespace(
            exec=unittest.mock.Mock(),
        )

        collection_grid_dialog.return_value = dialog

        plugin.open_collection_grid()

        build_calibre_state.assert_called_once_with(
            db,
        )

        collection_grid_dialog.assert_called_once()

        books, collections, excluded_collections, callback = (
            collection_grid_dialog.call_args.args
        )

        self.assertEqual(
            collections,
            {
                "Fantasía",
                "Historia",
            },
        )

        self.assertEqual(
            excluded_collections,
            set(),
        )

        self.assertEqual(
            {book.book_id for book in books},
            {1, 2},
        )

        self.assertEqual(
            books[0].title,
            "El Hobbit",
        )

        self.assertEqual(
            books[0].authors,
            "J. R. R. Tolkien",
        )

        self.assertEqual(
            books[0].collections,
            frozenset({"Fantasía"}),
        )

        callback(
            {1: frozenset({"Fantasía"})},
            {1: {"Fantasía"}},
            {"Fantasía"},
            set(),
            set(),
        )

        plugin._apply_grid_values.assert_called_once_with(
            {1: {"Fantasía"}},
            {"Fantasía"},
        )

        plugin._send_grid_update.assert_not_called()

        dialog.exec.assert_called_once_with()

    def test_apply_grid_values_writes_only_koreader_column(self):
        calls = []

        class Database:
            def __init__(self):
                self.preferences = {}

            def pref(
                self,
                key,
            ):
                return self.preferences.get(key)

            def set_pref(
                self,
                key,
                value,
            ):
                self.preferences[key] = value

            def set_field(
                self,
                field,
                values,
                allow_case_change=False,
            ):
                calls.append(
                    (
                        field,
                        values,
                        allow_case_change,
                    )
                )

        db = Database()

        gui = types.SimpleNamespace(
            current_db=types.SimpleNamespace(
                new_api=db,
            ),
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui

        current_memberships = {
            1: {"Fantasía", "Historia"},
            2: {"Terror"},
        }

        expected_values = {
            1: (
                "Fantasía",
                "Historia",
            ),
            2: ("Terror",),
        }

        plugin._apply_grid_values(
            current_memberships,
            {
                "Fantasía",
                "Historia",
                "Terror",
            },
        )

        self.assertEqual(
            calls,
            [
                (
                    COLLECTION_COLUMN_KEY,
                    expected_values,
                    False,
                ),
            ],
        )

        self.assertEqual(
            db.preferences,
            {
                "koreader_collections_empty": [],
            },
        )

    def test_apply_grid_values_persists_new_empty_collection(self):
        calls = []

        class Database:
            def __init__(self):
                self.preferences = {}

            def pref(
                self,
                key,
            ):
                return self.preferences.get(key)

            def set_pref(
                self,
                key,
                value,
            ):
                self.preferences[key] = value

            def set_field(
                self,
                field,
                values,
                allow_case_change=False,
            ):
                calls.append(
                    (
                        field,
                        values,
                        allow_case_change,
                    )
                )

        db = Database()

        gui = types.SimpleNamespace(
            current_db=types.SimpleNamespace(
                new_api=db,
            ),
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui

        plugin._apply_grid_values(
            current_memberships={},
            collections={"Nueva"},
        )

        self.assertEqual(
            calls,
            [
                (
                    COLLECTION_COLUMN_KEY,
                    {},
                    False,
                ),
            ],
        )

        self.assertEqual(
            db.preferences,
            {
                "koreader_collections_empty": ["Nueva"],
            },
        )

    def test_apply_grid_values_removes_empty_collection(self):
        calls = []

        class Database:
            def __init__(self):
                self.preferences = {
                    "koreader_collections_empty": [
                        "Historia",
                        "Terror",
                    ],
                }

            def pref(
                self,
                key,
            ):
                return self.preferences.get(key)

            def set_pref(
                self,
                key,
                value,
            ):
                self.preferences[key] = value

            def set_field(
                self,
                field,
                values,
                allow_case_change=False,
            ):
                calls.append(
                    (
                        field,
                        values,
                        allow_case_change,
                    )
                )

        db = Database()

        gui = types.SimpleNamespace(
            current_db=types.SimpleNamespace(
                new_api=db,
            ),
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui

        plugin._apply_grid_values(
            current_memberships={},
            collections={"Terror"},
        )

        self.assertEqual(
            calls,
            [
                (
                    COLLECTION_COLUMN_KEY,
                    {},
                    False,
                ),
            ],
        )

        self.assertEqual(
            db.preferences,
            {
                "koreader_collections_empty": ["Terror"],
            },
        )

    def test_apply_grid_values_removes_collection_from_empty_state_when_it_gets_books(
        self,
    ):
        calls = []

        class Database:
            def __init__(self):
                self.preferences = {
                    "koreader_collections_empty": [
                        "Historia",
                        "Terror",
                    ],
                }

            def pref(
                self,
                key,
            ):
                return self.preferences.get(key)

            def set_pref(
                self,
                key,
                value,
            ):
                self.preferences[key] = value

            def set_field(
                self,
                field,
                values,
                allow_case_change=False,
            ):
                calls.append(
                    (
                        field,
                        values,
                        allow_case_change,
                    )
                )

        db = Database()

        gui = types.SimpleNamespace(
            current_db=types.SimpleNamespace(
                new_api=db,
            ),
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui

        plugin._apply_grid_values(
            current_memberships={
                1: {"Historia"},
            },
            collections={
                "Historia",
                "Terror",
            },
        )

        self.assertEqual(
            calls,
            [
                (
                    COLLECTION_COLUMN_KEY,
                    {
                        1: ("Historia",),
                    },
                    False,
                ),
            ],
        )

        self.assertEqual(
            db.preferences,
            {
                "koreader_collections_empty": ["Terror"],
            },
        )

    @patch(
        "calibre_plugins.koreader_collections.action.get_icons",
        create=True,
        return_value=None,
    )
    def test_genesis_hides_action_when_no_device_is_connected(
        self,
        get_icons,
    ):
        device_signals = sys.modules["calibre.gui2.device"].device_signals

        gui = types.SimpleNamespace(
            device_connected=False,
            device_manager=types.SimpleNamespace(
                connected_device=None,
            ),
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui
        plugin.qaction = types.SimpleNamespace(
            setIcon=lambda *_args: None,
            triggered=types.SimpleNamespace(
                connect=lambda *_args: None,
            ),
            menu=lambda: None,
            setVisible=unittest.mock.Mock(),
        )

        plugin.genesis()

        plugin.qaction.setVisible.assert_called_once_with(
            False,
        )

        self.assertIsNotNone(
            device_signals.device_connection_changed.callback,
        )

    @patch(
        "calibre_plugins.koreader_collections.action.get_icons",
        create=True,
        return_value=None,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
    )
    def test_genesis_shows_action_when_koreader_is_connected(
        self,
        get_koreader_device,
        get_icons,
    ):
        device = types.SimpleNamespace()

        get_koreader_device.return_value = device

        gui = types.SimpleNamespace(
            device_connected=True,
            device_manager=types.SimpleNamespace(
                connected_device=device,
            ),
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui
        plugin.qaction = types.SimpleNamespace(
            setIcon=lambda *_args: None,
            triggered=types.SimpleNamespace(
                connect=lambda *_args: None,
            ),
            menu=lambda: None,
            setVisible=unittest.mock.Mock(),
        )

        plugin._refresh_koreader_collections = unittest.mock.Mock()

        plugin.genesis()

        plugin.qaction.setVisible.assert_called_once_with(
            True,
        )

    @patch(
        "calibre_plugins.koreader_collections.action.get_icons",
        create=True,
        return_value=None,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
        return_value=None,
    )
    def test_genesis_hides_action_for_non_koreader_device(
        self,
        get_koreader_device,
        get_icons,
    ):
        device = types.SimpleNamespace()

        gui = types.SimpleNamespace(
            device_connected=True,
            device_manager=types.SimpleNamespace(
                connected_device=device,
            ),
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui
        plugin.qaction = types.SimpleNamespace(
            setIcon=lambda *_args: None,
            triggered=types.SimpleNamespace(
                connect=lambda *_args: None,
            ),
            menu=lambda: None,
            setVisible=unittest.mock.Mock(),
        )

        plugin.genesis()

        plugin.qaction.setVisible.assert_called_once_with(
            False,
        )

    @patch(
        "calibre_plugins.koreader_collections.action.get_icons",
        create=True,
        return_value=None,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
    )
    def test_device_connection_makes_action_visible(
        self,
        get_koreader_device,
        get_icons,
    ):
        device = types.SimpleNamespace()

        get_koreader_device.return_value = device

        gui = types.SimpleNamespace(
            device_connected=False,
            device_manager=types.SimpleNamespace(
                connected_device=None,
            ),
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui
        plugin.qaction = types.SimpleNamespace(
            setIcon=lambda *_args: None,
            triggered=types.SimpleNamespace(
                connect=lambda *_args: None,
            ),
            menu=lambda: None,
            setVisible=unittest.mock.Mock(),
        )

        plugin.genesis()

        plugin.qaction.setVisible.assert_called_once_with(
            False,
        )

        plugin._refresh_koreader_collections = unittest.mock.Mock()

        plugin.qaction.setVisible.reset_mock()

        gui.device_manager.is_device_connected = True
        gui.device_manager.connected_device = device

        device_signals = sys.modules["calibre.gui2.device"].device_signals

        device_signals.device_connection_changed.emit(True)

        get_koreader_device.assert_called_with(
            device,
        )

        plugin.qaction.setVisible.assert_called_once_with(
            True,
        )

    @patch(
        "calibre_plugins.koreader_collections.action.get_icons",
        create=True,
        return_value=None,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
    )
    def test_device_disconnection_hides_action(
        self,
        get_koreader_device,
        get_icons,
    ):
        device = types.SimpleNamespace()

        get_koreader_device.return_value = device

        gui = types.SimpleNamespace(
            device_connected=True,
            device_manager=types.SimpleNamespace(
                connected_device=device,
            ),
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui
        plugin.qaction = types.SimpleNamespace(
            setIcon=lambda *_args: None,
            triggered=types.SimpleNamespace(
                connect=lambda *_args: None,
            ),
            menu=lambda: None,
            setVisible=unittest.mock.Mock(),
        )

        plugin._refresh_koreader_collections = unittest.mock.Mock()

        plugin.genesis()

        plugin.qaction.setVisible.assert_called_once_with(
            True,
        )

        plugin.qaction.setVisible.reset_mock()

        gui.device_manager.is_device_connected = False
        gui.device_manager.connected_device = None

        device_signals = sys.modules["calibre.gui2.device"].device_signals

        device_signals.device_connection_changed.emit(False)

        plugin.qaction.setVisible.assert_called_once_with(
            False,
        )

    @patch(
        "calibre_plugins.koreader_collections.action.set_empty_collections",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_empty_collections",
        return_value=set(),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_calibre_collections_from_koreader",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_calibre_state",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_device_book_index",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.has_collection_column",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.is_collection_column_owned",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
    )
    def test_device_connection_refreshes_collection_column(
        self,
        get_koreader_device,
        has_collection_column,
        is_collection_column_owned,
        build_device_book_index,
        build_calibre_state,
        build_calibre_collections_from_koreader,
        get_empty_collections,
        set_empty_collections,
    ):
        device = types.SimpleNamespace()

        db = types.SimpleNamespace(
            set_field=unittest.mock.Mock(),
        )

        gui = types.SimpleNamespace(
            current_db=types.SimpleNamespace(
                new_api=db,
            ),
            device_manager=types.SimpleNamespace(
                connected_device=device,
            ),
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin._koreader_base = None
        plugin.gui = gui
        plugin.qaction = types.SimpleNamespace(
            setVisible=unittest.mock.Mock(),
        )

        get_koreader_device.return_value = device

        build_device_book_index.return_value = {
            "uuid-1": {
                "lpath": "/mnt/us/koreader/books/book-1.epub",
                "book": None,
            },
        }

        build_calibre_state.return_value = (
            {
                "Fantas�a": {1},
            },
            {
                1: {
                    "id": 1,
                    "uuid": "uuid-1",
                    "collections": {"Fantas�a"},
                },
            },
        )

        koreader_collections = {
            "Fantas�a": {
                "/mnt/us/koreader/books/book-1.epub",
            },
        }

        plugin._get_koreader_collections = unittest.mock.Mock(
            return_value=koreader_collections,
        )

        build_calibre_collections_from_koreader.return_value = {
            "Fantasía": {1},
        }

        plugin._device_connection_changed(True)

        plugin._get_koreader_collections.assert_called_once_with(
            device,
        )

        build_calibre_collections_from_koreader.assert_called_once_with(
            koreader_collections,
            build_calibre_state.return_value[1],
        )

        db.set_field.assert_called_once_with(
            COLLECTION_COLUMN_KEY,
            {
                1: ("Fantasía",),
            },
            allow_case_change=False,
        )

    @patch(
        "calibre_plugins.koreader_collections.action.set_empty_collections",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_empty_collections",
        return_value=set(),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_calibre_collections_from_koreader",
        return_value={},
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_calibre_state",
        return_value=(
            {},
            {},
        ),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_device_book_index",
        return_value={},
    )
    @patch(
        "calibre_plugins.koreader_collections.action.has_collection_column",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.is_collection_column_owned",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
    )
    def test_device_connection_clears_collection_column_when_koreader_is_empty(
        self,
        get_koreader_device,
        has_collection_column,
        is_collection_column_owned,
        build_device_book_index,
        build_calibre_state,
        build_calibre_collections_from_koreader,
        get_empty_collections,
        set_empty_collections,
    ):
        device = types.SimpleNamespace()

        db = types.SimpleNamespace(
            set_field=unittest.mock.Mock(),
        )

        gui = types.SimpleNamespace(
            current_db=types.SimpleNamespace(
                new_api=db,
            ),
            device_manager=types.SimpleNamespace(
                connected_device=device,
            ),
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui
        plugin.qaction = types.SimpleNamespace(
            setVisible=unittest.mock.Mock(),
        )

        get_koreader_device.return_value = device

        koreader_collections = {}

        plugin._get_koreader_collections = unittest.mock.Mock(
            return_value=koreader_collections,
        )

        plugin._koreader_base = None

        plugin._device_connection_changed(True)

        plugin._get_koreader_collections.assert_called_once_with(
            device,
        )

        build_calibre_collections_from_koreader.return_value = {}

        build_calibre_collections_from_koreader.assert_called_once_with(
            koreader_collections,
            {},
        )

        db.set_field.assert_called_once_with(
            COLLECTION_COLUMN_KEY,
            {},
            allow_case_change=False,
        )

    @patch(
        "calibre_plugins.koreader_collections.action.error_dialog",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_sync_update",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_calibre_state",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_device_book_index",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.is_collection_column_owned",
        return_value=False,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.has_collection_column",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
    )
    def test_sync_collections_rejects_unowned_collection_column(
        self,
        get_koreader_device,
        has_collection_column,
        is_collection_column_owned,
        build_device_book_index,
        build_calibre_state,
        build_sync_update,
        error_dialog,
    ):
        device = types.SimpleNamespace(
            _call_client=unittest.mock.Mock(),
        )

        db = types.SimpleNamespace()

        gui = types.SimpleNamespace(
            current_db=types.SimpleNamespace(
                new_api=db,
            ),
            device_manager=types.SimpleNamespace(
                connected_device=device,
            ),
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui

        get_koreader_device.return_value = device

        plugin.sync_collections()

        has_collection_column.assert_called_once_with(
            db,
        )

        is_collection_column_owned.assert_called_once_with(
            db,
            "KOReader Collections",
        )

        build_calibre_state.assert_not_called()
        build_device_book_index.assert_not_called()
        build_sync_update.assert_not_called()
        device._call_client.assert_not_called()
        error_dialog.assert_called_once()

    @patch(
        "calibre_plugins.koreader_collections.action.has_collection_column",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.is_collection_column_owned",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_calibre_state",
        return_value=(
            {},
            {},
        ),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_device_book_index",
        return_value={},
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
    )
    def test_device_connection_ignores_koreader_collection_error(
        self,
        get_koreader_device,
        build_device_book_index,
        build_calibre_state,
        is_collection_column_owned,
        has_collection_column,
    ):
        device = types.SimpleNamespace()

        db = types.SimpleNamespace(
            set_field=unittest.mock.Mock(),
        )

        gui = types.SimpleNamespace(
            current_db=types.SimpleNamespace(
                new_api=db,
            ),
            device_manager=types.SimpleNamespace(
                connected_device=device,
            ),
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin._koreader_base = None
        plugin.gui = gui
        plugin.qaction = types.SimpleNamespace(
            setVisible=unittest.mock.Mock(),
        )

        get_koreader_device.return_value = device

        plugin._get_koreader_collections = unittest.mock.Mock(
            side_effect=RuntimeError("GET_COLLECTIONS failed"),
        )

        plugin._device_connection_changed(True)

        plugin._get_koreader_collections.assert_called_once_with(
            device,
        )

        db.set_field.assert_not_called()

    @patch(
        "calibre_plugins.koreader_collections.action.build_sync_update",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_calibre_state",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_device_book_index",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.has_collection_column",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.is_collection_column_owned",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
    )
    def test_sync_collections_does_not_send_empty_update(
        self,
        get_koreader_device,
        has_collection_column,
        is_collection_column_owned,
        build_device_book_index,
        build_calibre_state,
        build_sync_update,
    ):
        device = types.SimpleNamespace(
            _call_client=unittest.mock.Mock(),
        )

        db = types.SimpleNamespace()

        gui = types.SimpleNamespace(
            current_db=types.SimpleNamespace(
                new_api=db,
            ),
            device_manager=types.SimpleNamespace(
                connected_device=device,
            ),
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui

        get_koreader_device.return_value = device
        build_calibre_state.return_value = (
            {"Fantas�a": {1}},
            {
                1: {
                    "id": 1,
                    "uuid": "uuid-1",
                    "collections": {"Fantas�a"},
                },
            },
        )
        build_device_book_index.return_value = {
            "uuid-1": {
                "lpath": "/mnt/us/koreader/books/book-1.epub",
                "book": None,
            },
        }

        koreader_collections = {
            "Fantasía": {
                "book-1.epub",
            },
        }

        plugin._get_koreader_collections = unittest.mock.Mock(
            return_value=koreader_collections,
        )

        build_sync_update.return_value = {}

        with patch(
            "calibre_plugins.koreader_collections.action.info_dialog",
        ) as info_dialog:
            plugin.sync_collections()

        plugin._get_koreader_collections.assert_called_once_with(
            device,
        )

        build_sync_update.assert_called_once_with(
            {"Fantas�a": {1}},
            build_calibre_state.return_value[1],
            build_device_book_index.return_value,
            koreader_collections,
            set(),
        )

        device._call_client.assert_not_called()

        info_dialog.assert_called_once()

    @patch(
        "calibre_plugins.koreader_collections.action.build_sync_update",
        return_value={
            "add": {
                "Fantasía": {
                    "book-1.epub",
                },
            },
            "add_collections": {
                "Fantasía",
            },
        },
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_calibre_state",
        return_value=(
            {"Fantas�a": {1}},
            {
                1: {
                    "id": 1,
                    "uuid": "uuid-1",
                    "collections": {"Fantas�a"},
                },
            },
        ),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_device_book_index",
        return_value={
            "uuid-1": {
                "lpath": "/mnt/us/koreader/books/book-1.epub",
                "book": None,
            },
        },
    )
    @patch(
        "calibre_plugins.koreader_collections.action.has_collection_column",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.is_collection_column_owned",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
    )
    def test_sync_collections_adds_new_collection(
        self,
        get_koreader_device,
        has_collection_column,
        is_collection_column_owned,
        build_device_book_index,
        build_calibre_state,
        build_sync_update,
    ):
        device = types.SimpleNamespace(
            _call_client=unittest.mock.Mock(
                return_value=("OK", {}),
            ),
        )

        db = types.SimpleNamespace()

        gui = types.SimpleNamespace(
            current_db=types.SimpleNamespace(
                new_api=db,
            ),
            device_manager=types.SimpleNamespace(
                connected_device=device,
            ),
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui

        get_koreader_device.return_value = device

        koreader_collections = {}

        plugin._get_koreader_collections = unittest.mock.Mock(
            return_value=koreader_collections,
        )

        with patch(
            "calibre_plugins.koreader_collections.action.info_dialog",
        ) as info_dialog:
            plugin.sync_collections()

        plugin._get_koreader_collections.assert_called_once_with(
            device,
        )

        build_sync_update.assert_called_once_with(
            {"Fantas�a": {1}},
            build_calibre_state.return_value[1],
            build_device_book_index.return_value,
            koreader_collections,
            set(),
        )

        device._call_client.assert_called_once_with(
            "UPDATE_COLLECTIONS",
            {
                "add": {
                    "Fantasía": [
                        "book-1.epub",
                    ],
                },
                "add_collections": [
                    "Fantasía",
                ],
            },
            wait_for_response=True,
        )

        info_dialog.assert_called_once()

    @patch(
        "calibre_plugins.koreader_collections.action.build_sync_update",
        return_value={
            "remove_collections": {
                "Antigua",
            },
        },
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_calibre_state",
        return_value=(
            {},
            {},
        ),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_device_book_index",
        return_value={},
    )
    @patch(
        "calibre_plugins.koreader_collections.action.has_collection_column",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.is_collection_column_owned",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
    )
    def test_sync_collections_removes_koreader_only_collection(
        self,
        get_koreader_device,
        has_collection_column,
        is_collection_column_owned,
        build_device_book_index,
        build_calibre_state,
        build_sync_update,
    ):
        device = types.SimpleNamespace(
            _call_client=unittest.mock.Mock(
                return_value=("OK", {}),
            ),
        )

        db = types.SimpleNamespace()

        gui = types.SimpleNamespace(
            current_db=types.SimpleNamespace(
                new_api=db,
            ),
            device_manager=types.SimpleNamespace(
                connected_device=device,
            ),
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui

        get_koreader_device.return_value = device

        koreader_collections = {
            "Antigua": set(),
        }

        plugin._get_koreader_collections = unittest.mock.Mock(
            return_value=koreader_collections,
        )

        with patch(
            "calibre_plugins.koreader_collections.action.info_dialog",
        ) as info_dialog:
            plugin.sync_collections()

        plugin._get_koreader_collections.assert_called_once_with(
            device,
        )

        build_sync_update.assert_called_once_with(
            {},
            build_calibre_state.return_value[1],
            build_device_book_index.return_value,
            koreader_collections,
            set(),
        )

        device._call_client.assert_called_once_with(
            "UPDATE_COLLECTIONS",
            {
                "remove_collections": [
                    "Antigua",
                ],
            },
            wait_for_response=True,
        )

        info_dialog.assert_called_once()

    @patch(
        "calibre_plugins.koreader_collections.action.build_sync_update",
        return_value={
            "add": {
                "Fantasía": {
                    "book-2.epub",
                },
            },
            "remove": {
                "Fantasía": {
                    "book-1.epub",
                },
            },
        },
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_calibre_state",
        return_value=(
            {"Fantas�a": {2}},
            {
                2: {
                    "id": 2,
                    "uuid": "uuid-2",
                    "collections": {"Fantas�a"},
                },
            },
        ),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_device_book_index",
        return_value={
            "uuid-1": {
                "lpath": "/mnt/us/koreader/books/book-1.epub",
                "book": None,
            },
            "uuid-2": {
                "lpath": "/mnt/us/koreader/books/book-2.epub",
                "book": None,
            },
        },
    )
    @patch(
        "calibre_plugins.koreader_collections.action.has_collection_column",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.is_collection_column_owned",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
    )
    def test_sync_collections_updates_memberships(
        self,
        get_koreader_device,
        has_collection_column,
        is_collection_column_owned,
        build_device_book_index,
        build_calibre_state,
        build_sync_update,
    ):
        device = types.SimpleNamespace(
            _call_client=unittest.mock.Mock(
                return_value=("OK", {}),
            ),
        )

        db = types.SimpleNamespace()

        gui = types.SimpleNamespace(
            current_db=types.SimpleNamespace(
                new_api=db,
            ),
            device_manager=types.SimpleNamespace(
                connected_device=device,
            ),
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui

        get_koreader_device.return_value = device

        koreader_collections = {
            "Fantasía": {
                "book-1.epub",
            },
        }

        plugin._get_koreader_collections = unittest.mock.Mock(
            return_value=koreader_collections,
        )

        with patch(
            "calibre_plugins.koreader_collections.action.info_dialog",
        ):
            plugin.sync_collections()

        self.assertEqual(
            plugin._koreader_base,
            build_calibre_state.return_value[0],
        )

        build_sync_update.assert_called_once_with(
            {"Fantas�a": {2}},
            build_calibre_state.return_value[1],
            build_device_book_index.return_value,
            koreader_collections,
            set(),
        )

        device._call_client.assert_called_once_with(
            "UPDATE_COLLECTIONS",
            {
                "add": {
                    "Fantasía": [
                        "book-2.epub",
                    ],
                },
                "remove": {
                    "Fantasía": [
                        "book-1.epub",
                    ],
                },
            },
            wait_for_response=True,
        )

    @patch(
        "calibre_plugins.koreader_collections.action.build_sync_update",
        return_value={
            "add_collections": {
                "Vac�a",
            },
        },
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_calibre_state",
        return_value=(
            {"Vac�a": set()},
            {},
        ),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_device_book_index",
        return_value={},
    )
    @patch(
        "calibre_plugins.koreader_collections.action.has_collection_column",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.is_collection_column_owned",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
    )
    def test_sync_collections_creates_empty_collection(
        self,
        get_koreader_device,
        has_collection_column,
        is_collection_column_owned,
        build_device_book_index,
        build_calibre_state,
        build_sync_update,
    ):
        device = types.SimpleNamespace(
            _call_client=unittest.mock.Mock(
                return_value=("OK", {}),
            ),
        )

        db = types.SimpleNamespace()

        gui = types.SimpleNamespace(
            current_db=types.SimpleNamespace(
                new_api=db,
            ),
            device_manager=types.SimpleNamespace(
                connected_device=device,
            ),
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui

        get_koreader_device.return_value = device

        koreader_collections = {}

        plugin._get_koreader_collections = unittest.mock.Mock(
            return_value=koreader_collections,
        )

        with patch(
            "calibre_plugins.koreader_collections.action.info_dialog",
        ):
            plugin.sync_collections()

        build_sync_update.assert_called_once_with(
            {"Vac�a": set()},
            build_calibre_state.return_value[1],
            build_device_book_index.return_value,
            koreader_collections,
            set(),
        )

        device._call_client.assert_called_once_with(
            "UPDATE_COLLECTIONS",
            {
                "add_collections": [
                    "Vac�a",
                ],
            },
            wait_for_response=True,
        )

    @patch(
        "calibre_plugins.koreader_collections.action.error_dialog",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_sync_update",
        return_value={
            "remove_collections": {
                "Antigua",
            },
        },
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_calibre_state",
        return_value=(
            {},
            {},
        ),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_device_book_index",
        return_value={},
    )
    @patch(
        "calibre_plugins.koreader_collections.action.has_collection_column",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.is_collection_column_owned",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
    )
    def test_sync_collections_handles_update_error(
        self,
        get_koreader_device,
        has_collection_column,
        is_collection_column_owned,
        build_device_book_index,
        build_calibre_state,
        build_sync_update,
        error_dialog,
    ):
        device = types.SimpleNamespace(
            _call_client=unittest.mock.Mock(
                return_value=("ERROR", {"message": "failure"}),
            ),
        )

        db = types.SimpleNamespace()

        gui = types.SimpleNamespace(
            current_db=types.SimpleNamespace(
                new_api=db,
            ),
            device_manager=types.SimpleNamespace(
                connected_device=device,
            ),
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui

        get_koreader_device.return_value = device

        koreader_collections = {
            "Antigua": set(),
        }

        plugin._get_koreader_collections = unittest.mock.Mock(
            return_value=koreader_collections,
        )

        plugin.sync_collections()

        device._call_client.assert_called_once_with(
            "UPDATE_COLLECTIONS",
            {
                "remove_collections": [
                    "Antigua",
                ],
            },
            wait_for_response=True,
        )

        error_dialog.assert_called_once()

    @patch(
        "calibre_plugins.koreader_collections.action.set_empty_collections",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_empty_collections",
        return_value=set(),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_calibre_collections_from_koreader",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_calibre_state",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_device_book_index",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.is_collection_column_owned",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.has_collection_column",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
    )
    def test_device_connection_establishes_koreader_base(
        self,
        get_koreader_device,
        has_collection_column,
        is_collection_column_owned,
        build_device_book_index,
        build_calibre_state,
        build_calibre_collections_from_koreader,
        get_empty_collections,
        set_empty_collections,
    ):
        device = types.SimpleNamespace()

        db = types.SimpleNamespace(
            set_field=unittest.mock.Mock(),
        )

        gui = types.SimpleNamespace(
            current_db=types.SimpleNamespace(
                new_api=db,
            ),
            device_manager=types.SimpleNamespace(
                connected_device=device,
            ),
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin._koreader_base = None
        plugin.gui = gui
        plugin.qaction = types.SimpleNamespace(
            setVisible=unittest.mock.Mock(),
        )

        get_koreader_device.return_value = device

        calibre_collections = {
            "Fantasía": {1},
        }
        calibre_books = {
            1: {
                "id": 1,
                "uuid": "uuid-1",
                "collections": {"Fantasía"},
            },
        }

        build_calibre_state.return_value = (
            calibre_collections,
            calibre_books,
        )

        device_books = {
            "uuid-1": {
                "lpath": "/mnt/us/koreader/books/book-1.epub",
                "book": None,
            },
        }
        build_device_book_index.return_value = device_books

        koreader_collections = {
            "Fantasía": {
                "/mnt/us/koreader/books/book-1.epub",
            },
            "Historia": set(),
        }

        plugin._get_koreader_collections = unittest.mock.Mock(
            return_value=koreader_collections,
        )

        new_base = {
            "Fantasía": {1},
            "Historia": set(),
        }
        build_calibre_collections_from_koreader.return_value = new_base

        plugin._device_connection_changed(True)

        plugin._get_koreader_collections.assert_called_once_with(
            device,
        )

        build_calibre_collections_from_koreader.assert_called_once_with(
            koreader_collections,
            calibre_books,
        )

        db.set_field.assert_called_once_with(
            COLLECTION_COLUMN_KEY,
            {
                1: ("Fantasía",),
            },
            allow_case_change=False,
        )

        self.assertEqual(
            plugin._koreader_base,
            new_base,
        )

        set_empty_collections.assert_called_once_with(
            db,
            {"Historia"},
        )

    @patch(
        "calibre_plugins.koreader_collections.action.set_empty_collections",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_empty_collections",
        return_value=set(),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_calibre_collections_from_koreader",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_calibre_state",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_device_book_index",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.is_collection_column_owned",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.has_collection_column",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
    )
    def test_device_connection_rebases_pending_calibre_changes(
        self,
        get_koreader_device,
        has_collection_column,
        is_collection_column_owned,
        build_device_book_index,
        build_calibre_state,
        build_calibre_collections_from_koreader,
        get_empty_collections,
        set_empty_collections,
    ):
        device = types.SimpleNamespace()

        db = types.SimpleNamespace(
            set_field=unittest.mock.Mock(),
        )

        gui = types.SimpleNamespace(
            current_db=types.SimpleNamespace(
                new_api=db,
            ),
            device_manager=types.SimpleNamespace(
                connected_device=device,
            ),
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui
        plugin.qaction = types.SimpleNamespace(
            setVisible=unittest.mock.Mock(),
        )

        get_koreader_device.return_value = device

        # Previous KOReader base:
        #
        # Fantasía: book 1
        # Historia: book 2
        #
        plugin._koreader_base = {
            "Fantasía": {1},
            "Historia": {2},
        }

        # Since that base was established, the user changed Calibre:
        #
        # - added book 3 to Fantasía
        # - removed book 2 from Historia
        # - created a completely new collection "Nueva"
        calibre_collections = {
            "Fantasía": {1, 3},
            "Historia": set(),
            "Nueva": {4},
        }

        calibre_books = {
            1: {
                "id": 1,
                "uuid": "uuid-1",
                "collections": {"Fantasía"},
            },
            2: {
                "id": 2,
                "uuid": "uuid-2",
                "collections": set(),
            },
            3: {
                "id": 3,
                "uuid": "uuid-3",
                "collections": {"Fantasía"},
            },
            4: {
                "id": 4,
                "uuid": "uuid-4",
                "collections": {"Nueva"},
            },
        }

        build_calibre_state.return_value = (
            calibre_collections,
            calibre_books,
        )

        device_books = {
            "uuid-1": {
                "lpath": "/mnt/us/koreader/books/book-1.epub",
                "book": None,
            },
            "uuid-2": {
                "lpath": "/mnt/us/koreader/books/book-2.epub",
                "book": None,
            },
            "uuid-3": {
                "lpath": "/mnt/us/koreader/books/book-3.epub",
                "book": None,
            },
            "uuid-4": {
                "lpath": "/mnt/us/koreader/books/book-4.epub",
                "book": None,
            },
        }

        build_device_book_index.return_value = device_books

        # KOReader changed directly since the previous base:
        #
        # - added book 5 to Fantasía
        # - created "Directa"
        #
        koreader_collections = {
            "Fantasía": {
                "/mnt/us/koreader/books/book-1.epub",
                "/mnt/us/koreader/books/book-5.epub",
            },
            "Directa": set(),
        }

        plugin._get_koreader_collections = unittest.mock.Mock(
            return_value=koreader_collections,
        )

        new_base = {
            "Fantasía": {1},
            "Directa": set(),
        }

        build_calibre_collections_from_koreader.return_value = new_base

        plugin._device_connection_changed(True)

        # The pending Calibre changes must be reapplied to the new
        # KOReader base:
        #
        # Fantasía:
        #   new base {1}
        #   + pending Calibre addition {3}
        #   = {1, 3}
        #
        # Historia:
        #   removed from Calibre, so it stays absent
        #
        # Nueva:
        #   created in Calibre, so it is preserved
        #
        # Directa:
        #   created directly in KOReader, so it is preserved
        expected_values = {
            1: ("Fantasía",),
            2: (),
            3: ("Fantasía",),
            4: ("Nueva",),
        }

        db.set_field.assert_called_once_with(
            COLLECTION_COLUMN_KEY,
            expected_values,
            allow_case_change=False,
        )

        self.assertEqual(
            plugin._koreader_base,
            new_base,
        )

    @patch(
        "calibre_plugins.koreader_collections.action.set_empty_collections",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_empty_collections",
        return_value=set(),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_calibre_collections_from_koreader",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_calibre_state",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_device_book_index",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.is_collection_column_owned",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.has_collection_column",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
    )
    def test_device_connection_rebases_membership_changes_on_new_koreader_state(
        self,
        get_koreader_device,
        has_collection_column,
        is_collection_column_owned,
        build_device_book_index,
        build_calibre_state,
        build_calibre_collections_from_koreader,
        get_empty_collections,
        set_empty_collections,
    ):
        device = types.SimpleNamespace()

        db = types.SimpleNamespace(
            set_field=unittest.mock.Mock(),
        )

        gui = types.SimpleNamespace(
            current_db=types.SimpleNamespace(
                new_api=db,
            ),
            device_manager=types.SimpleNamespace(
                connected_device=device,
            ),
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui
        plugin.qaction = types.SimpleNamespace(
            setVisible=unittest.mock.Mock(),
        )

        get_koreader_device.return_value = device

        # Previous KOReader base:
        #
        # Fantasía = {1, 2}
        #
        plugin._koreader_base = {
            "Fantasía": {1, 2},
        }

        # Pending changes made in Calibre:
        #
        # + book 3
        # - book 2
        #
        calibre_collections = {
            "Fantasía": {1, 3},
        }

        calibre_books = {
            1: {
                "id": 1,
                "uuid": "uuid-1",
                "collections": {"Fantasía"},
            },
            2: {
                "id": 2,
                "uuid": "uuid-2",
                "collections": set(),
            },
            3: {
                "id": 3,
                "uuid": "uuid-3",
                "collections": {"Fantasía"},
            },
            4: {
                "id": 4,
                "uuid": "uuid-4",
                "collections": set(),
            },
        }

        build_calibre_state.return_value = (
            calibre_collections,
            calibre_books,
        )

        device_books = {
            "uuid-1": {
                "lpath": "/mnt/us/koreader/books/book-1.epub",
                "book": None,
            },
            "uuid-2": {
                "lpath": "/mnt/us/koreader/books/book-2.epub",
                "book": None,
            },
            "uuid-3": {
                "lpath": "/mnt/us/koreader/books/book-3.epub",
                "book": None,
            },
            "uuid-4": {
                "lpath": "/mnt/us/koreader/books/book-4.epub",
                "book": None,
            },
        }

        build_device_book_index.return_value = device_books

        # KOReader changed directly since the previous base:
        #
        # - removed book 1
        # + added book 4
        #
        koreader_collections = {
            "Fantasía": {
                "/mnt/us/koreader/books/book-2.epub",
                "/mnt/us/koreader/books/book-4.epub",
            },
        }

        plugin._get_koreader_collections = unittest.mock.Mock(
            return_value=koreader_collections,
        )

        new_base = {
            "Fantasía": {2, 4},
        }

        build_calibre_collections_from_koreader.return_value = new_base

        plugin._device_connection_changed(True)

        # Pending Calibre changes are calculated against the OLD base:
        #
        # old base: {1, 2}
        # desired:  {1, 3}
        #
        # additions = {3}
        # removals  = {2}
        #
        # They are then applied to the NEW KOReader base:
        #
        # new base: {2, 4}
        # + {3}
        # - {2}
        # = {3, 4}
        #
        expected_values = {
            1: (),
            2: (),
            3: ("Fantasía",),
            4: ("Fantasía",),
        }

        db.set_field.assert_called_once_with(
            COLLECTION_COLUMN_KEY,
            expected_values,
            allow_case_change=False,
        )

        self.assertEqual(
            plugin._koreader_base,
            new_base,
        )

    @patch(
        "calibre_plugins.koreader_collections.action.set_empty_collections",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_empty_collections",
        return_value=set(),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_calibre_collections_from_koreader",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_calibre_state",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_device_book_index",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.is_collection_column_owned",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.has_collection_column",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_excluded_collections",
        return_value={"Protegida"},
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
    )
    def test_device_connection_preserves_excluded_collections_during_rebase(
        self,
        get_koreader_device,
        get_excluded_collections,
        has_collection_column,
        is_collection_column_owned,
        build_device_book_index,
        build_calibre_state,
        build_calibre_collections_from_koreader,
        get_empty_collections,
        set_empty_collections,
    ):
        device = types.SimpleNamespace()

        db = types.SimpleNamespace(
            set_field=unittest.mock.Mock(),
        )

        gui = types.SimpleNamespace(
            current_db=types.SimpleNamespace(
                new_api=db,
            ),
            device_manager=types.SimpleNamespace(
                connected_device=device,
            ),
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui
        plugin.qaction = types.SimpleNamespace(
            setVisible=unittest.mock.Mock(),
        )

        get_koreader_device.return_value = device

        # Previous KOReader base.
        plugin._koreader_base = {
            "Fantasía": {1, 2},
            "Protegida": {10, 11},
        }

        # Calibre contains pending changes to Fantasía, but the excluded
        # collection Protegida must remain exactly as represented in Calibre.
        calibre_collections = {
            "Fantasía": {1, 3},
            "Protegida": {20, 21},
        }

        calibre_books = {
            1: {
                "id": 1,
                "uuid": "uuid-1",
                "collections": {"Fantasía"},
            },
            2: {
                "id": 2,
                "uuid": "uuid-2",
                "collections": set(),
            },
            3: {
                "id": 3,
                "uuid": "uuid-3",
                "collections": {"Fantasía"},
            },
            10: {
                "id": 10,
                "uuid": "uuid-10",
                "collections": set(),
            },
            11: {
                "id": 11,
                "uuid": "uuid-11",
                "collections": set(),
            },
            20: {
                "id": 20,
                "uuid": "uuid-20",
                "collections": {"Protegida"},
            },
            21: {
                "id": 21,
                "uuid": "uuid-21",
                "collections": {"Protegida"},
            },
        }

        build_calibre_state.return_value = (
            calibre_collections,
            calibre_books,
        )

        device_books = {
            uuid: {
                "lpath": f"/mnt/us/koreader/books/{uuid}.epub",
                "book": None,
            }
            for uuid in (
                "uuid-1",
                "uuid-2",
                "uuid-3",
                "uuid-10",
                "uuid-11",
                "uuid-20",
                "uuid-21",
            )
        }

        build_device_book_index.return_value = device_books

        # KOReader changed both collections directly.
        koreader_collections = {
            "Fantasía": {
                "/mnt/us/koreader/books/uuid-2.epub",
                "/mnt/us/koreader/books/uuid-3.epub",
            },
            "Protegida": {
                "/mnt/us/koreader/books/uuid-10.epub",
            },
        }

        plugin._get_koreader_collections = unittest.mock.Mock(
            return_value=koreader_collections,
        )

        new_base = {
            "Fantasía": {2, 3},
            "Protegida": {10},
        }

        build_calibre_collections_from_koreader.return_value = new_base

        plugin._device_connection_changed(True)

        # Fantasía is managed:
        #
        # old base: {1, 2}
        # desired:  {1, 3}
        #
        # pending additions = {3}
        # pending removals  = {2}
        #
        # new base: {2, 3}
        # result:    {3}
        #
        # Protegida is excluded and must remain exactly as it was in Calibre:
        # {20, 21}, despite KOReader returning {10}.
        expected_values = {
            1: (),
            2: (),
            3: ("Fantasía",),
            10: (),
            11: (),
            20: ("Protegida",),
            21: ("Protegida",),
        }

        db.set_field.assert_called_once_with(
            COLLECTION_COLUMN_KEY,
            expected_values,
            allow_case_change=False,
        )

        self.assertEqual(
            plugin._koreader_base,
            new_base,
        )

    @patch(
        "calibre_plugins.koreader_collections.action.set_empty_collections",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_empty_collections",
        return_value=set(),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_calibre_collections_from_koreader",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_device_book_index",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_calibre_state",
    )
    def test_device_connection_removes_excluded_collection_absent_from_calibre(
        self,
        build_calibre_state,
        build_device_book_index,
        build_calibre_collections_from_koreader,
        get_empty_collections,
        set_empty_collections,
    ):
        device = types.SimpleNamespace()

        db = types.SimpleNamespace(
            set_field=unittest.mock.Mock(),
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = types.SimpleNamespace(
            current_db=types.SimpleNamespace(
                new_api=db,
            ),
        )

        plugin._koreader_base = {
            "Fantasía": {1},
            "Protegida": {2},
        }

        calibre_collections = {
            "Fantasía": {1},
        }

        calibre_books = {
            1: {
                "id": 1,
                "uuid": "uuid-1",
                "collections": {"Fantasía"},
            },
            2: {
                "id": 2,
                "uuid": "uuid-2",
                "collections": set(),
            },
        }

        build_calibre_state.return_value = (
            calibre_collections,
            calibre_books,
        )

        device_books = {
            "uuid-1": {
                "lpath": "/mnt/us/koreader/books/uuid-1.epub",
                "book": None,
            },
            "uuid-2": {
                "lpath": "/mnt/us/koreader/books/uuid-2.epub",
                "book": None,
            },
        }

        build_device_book_index.return_value = device_books

        koreader_collections = {
            "Fantasía": {
                "/mnt/us/koreader/books/uuid-1.epub",
            },
            "Protegida": {
                "/mnt/us/koreader/books/uuid-2.epub",
            },
        }

        plugin._get_koreader_collections = unittest.mock.Mock(
            return_value=koreader_collections,
        )

        build_calibre_collections_from_koreader.return_value = {
            "Fantasía": {1},
            "Protegida": {2},
        }

        get_empty_collections.return_value = set()

        excluded_collections = {"Protegida"}

        with patch(
            "calibre_plugins.koreader_collections.action.get_excluded_collections",
            return_value=excluded_collections,
        ):
            plugin._refresh_koreader_collections(device)

        db.set_field.assert_called_once_with(
            COLLECTION_COLUMN_KEY,
            {
                1: ("Fantasía",),
                2: (),
            },
            allow_case_change=False,
        )

        self.assertEqual(
            plugin._koreader_base,
            {
                "Fantasía": {1},
                "Protegida": {2},
            },
        )

    @patch(
        "calibre_plugins.koreader_collections.action.get_collection_column_name",
        return_value="KOReader Collections",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.create_collection_column",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.has_collection_column",
        return_value=False,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.info_dialog",
    )
    def test_ensure_collection_column_creates_missing_column(
        self,
        info_dialog,
        has_collection_column,
        create_collection_column,
        get_collection_column_name,
    ):
        class Button:
            def __init__(self):
                self.clicked = types.SimpleNamespace(
                    connect=unittest.mock.Mock(),
                    disconnect=unittest.mock.Mock(),
                )
                self.setIcon = unittest.mock.Mock()

        class Dialog:
            def __init__(self):
                self.bb = types.SimpleNamespace(
                    addButton=unittest.mock.Mock(
                        return_value=Button(),
                    ),
                )
                self.do_restart = None
                self.set_details = unittest.mock.Mock()
                self.exec = unittest.mock.Mock()

        dialog = Dialog()
        info_dialog.return_value = dialog

        gui = types.SimpleNamespace(
            quit=unittest.mock.Mock(),
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui

        db = object()

        result = plugin._ensure_collection_column(
            db,
        )

        self.assertFalse(
            result,
        )

        get_collection_column_name.assert_called_once_with()

        has_collection_column.assert_called_once_with(
            db,
        )

        create_collection_column.assert_called_once_with(
            db,
            "KOReader Collections",
        )

        info_dialog.assert_called_once_with(
            gui,
            "Restart needed",
            (
                "The KOReader Collections custom column has been "
                "created.<br><br>"
                "Please restart Calibre before using KOReader Collections."
            ),
            show_copy_button=False,
        )

        gui.quit.assert_not_called()

    @patch(
        "calibre_plugins.koreader_collections.action.get_collection_column_name",
        return_value="KOReader Collections",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.is_collection_column_owned",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.has_collection_column",
        return_value=True,
    )
    def test_ensure_collection_column_accepts_owned_column(
        self,
        has_collection_column,
        is_collection_column_owned,
        get_collection_column_name,
    ):
        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )

        db = object()

        result = plugin._ensure_collection_column(
            db,
        )

        self.assertTrue(
            result,
        )

        get_collection_column_name.assert_called_once_with()

        has_collection_column.assert_called_once_with(
            db,
        )

        is_collection_column_owned.assert_called_once_with(
            db,
            "KOReader Collections",
        )

    @patch(
        "calibre_plugins.koreader_collections.action.get_collection_column_name",
        return_value="KOReader Collections",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.is_collection_column_owned",
        return_value=False,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.has_collection_column",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.error_dialog",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.create_collection_column",
    )
    def test_ensure_collection_column_rejects_unowned_column(
        self,
        create_collection_column,
        error_dialog,
        has_collection_column,
        is_collection_column_owned,
        get_collection_column_name,
    ):
        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )

        gui = types.SimpleNamespace()
        plugin.gui = gui

        db = object()

        result = plugin._ensure_collection_column(
            db,
        )

        self.assertFalse(
            result,
        )

        get_collection_column_name.assert_called_once_with()

        has_collection_column.assert_called_once_with(
            db,
        )

        is_collection_column_owned.assert_called_once_with(
            db,
            "KOReader Collections",
        )

        create_collection_column.assert_not_called()

        error_dialog.assert_called_once_with(
            gui,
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

    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
        return_value=None,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.error_dialog",
    )
    def test_force_get_collections_without_device(
        self,
        error_dialog,
        get_koreader_device,
    ):
        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )

        gui = types.SimpleNamespace(
            device_manager=types.SimpleNamespace(
                connected_device=None,
            ),
        )
        plugin.gui = gui

        plugin.force_get_collections()

        get_koreader_device.assert_called_once_with(
            None,
        )

        error_dialog.assert_called_once_with(
            gui,
            "KOReader Collections",
            "KOReader is not connected.",
            show=True,
        )

    @patch(
        "calibre_plugins.koreader_collections.action.info_dialog",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.KOReaderCollections._refresh_koreader_collections",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
    )
    def test_force_get_collections_success(
        self,
        get_koreader_device,
        refresh_koreader_collections,
        info_dialog,
    ):
        device = object()
        get_koreader_device.return_value = device

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )

        gui = types.SimpleNamespace(
            device_manager=types.SimpleNamespace(
                connected_device=object(),
            ),
        )
        plugin.gui = gui

        plugin.force_get_collections()

        get_koreader_device.assert_called_once_with(
            gui.device_manager.connected_device,
        )

        refresh_koreader_collections.assert_called_once_with(
            device,
            force=True,
        )

        info_dialog.assert_called_once_with(
            gui,
            "KOReader Collections",
            "KOReader collections retrieved successfully.",
            show=True,
        )

    @patch(
        "calibre_plugins.koreader_collections.action.error_dialog",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.KOReaderCollections._refresh_koreader_collections",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
    )
    def test_force_get_collections_handles_refresh_error(
        self,
        get_koreader_device,
        refresh_koreader_collections,
        error_dialog,
    ):
        device = object()
        get_koreader_device.return_value = device
        refresh_koreader_collections.side_effect = RuntimeError(
            "GET_COLLECTIONS failed",
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )

        gui = types.SimpleNamespace(
            device_manager=types.SimpleNamespace(
                connected_device=object(),
            ),
        )
        plugin.gui = gui

        plugin.force_get_collections()

        get_koreader_device.assert_called_once_with(
            gui.device_manager.connected_device,
        )

        refresh_koreader_collections.assert_called_once_with(
            device,
            force=True,
        )

        error_dialog.assert_called_once_with(
            gui,
            "KOReader Collections",
            (
                "Could not retrieve KOReader collections.\n\n"
                "RuntimeError: GET_COLLECTIONS failed"
            ),
            show=True,
        )

    @patch(
        "calibre_plugins.koreader_collections.action.device_signals",
    )
    def test_genesis_returns_when_menu_is_missing(
        self,
        device_signals,
    ):
        action_module = sys.modules["calibre_plugins.koreader_collections.action"]

        action_module.get_icons = unittest.mock.Mock(
            return_value=None,
        )

        qaction = types.SimpleNamespace(
            setIcon=unittest.mock.Mock(),
            triggered=types.SimpleNamespace(
                connect=unittest.mock.Mock(),
            ),
            menu=unittest.mock.Mock(
                return_value=None,
            ),
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )

        plugin.qaction = qaction
        plugin.gui = types.SimpleNamespace(
            device_connected=False,
        )

        plugin._device_connection_changed = unittest.mock.Mock()
        plugin.create_menu_action = unittest.mock.Mock()

        plugin.genesis()

        action_module.get_icons.assert_called_once_with(
            "images/icon.png",
            "KOReader Collections",
        )

        qaction.setIcon.assert_called_once_with(
            None,
        )

        qaction.triggered.connect.assert_called_once_with(
            plugin.sync_collections,
        )

        device_signals.device_connection_changed.connect.assert_called_once_with(
            plugin._device_connection_changed,
        )

        plugin._device_connection_changed.assert_called_once_with(
            False,
        )

        qaction.menu.assert_called_once_with()

        plugin.create_menu_action.assert_not_called()

        del action_module.get_icons

    def test_genesis_creates_menu_actions_when_menu_exists(self):
        action_module = sys.modules["calibre_plugins.koreader_collections.action"]

        action_module.get_icons = unittest.mock.Mock(
            return_value=None,
        )

        menu = types.SimpleNamespace(addSeparator=lambda: None)

        qaction = types.SimpleNamespace(
            setIcon=unittest.mock.Mock(),
            triggered=types.SimpleNamespace(
                connect=unittest.mock.Mock(),
            ),
            menu=unittest.mock.Mock(
                return_value=menu,
            ),
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )

        plugin.qaction = qaction
        plugin.gui = types.SimpleNamespace(
            device_connected=False,
        )

        plugin._device_connection_changed = unittest.mock.Mock()
        plugin.create_menu_action = unittest.mock.Mock()

        plugin.genesis()

        action_module.get_icons.assert_called_once_with(
            "images/icon.png",
            "KOReader Collections",
        )

        qaction.setIcon.assert_called_once_with(
            None,
        )

        qaction.triggered.connect.assert_called_once_with(
            plugin.sync_collections,
        )

        plugin._device_connection_changed.assert_called_once_with(
            False,
        )

        qaction.menu.assert_called_once_with()

        self.assertEqual(
            plugin.create_menu_action.call_count,
            3,
        )

        plugin.create_menu_action.assert_any_call(
            menu,
            "open_collection_grid",
            "Edit collections",
            icon=None,
            triggered=plugin.open_collection_grid,
        )

        plugin.create_menu_action.assert_any_call(
            menu,
            "force_get_collections",
            "Force GET collections",
            icon=None,
            triggered=plugin.force_get_collections,
        )

        plugin.create_menu_action.assert_any_call(
            menu,
            "open_help",
            "Help",
            icon=None,
            triggered=plugin.open_help,
        )

        del action_module.get_icons

    @patch(
        "calibre_plugins.koreader_collections.action.error_dialog",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
        return_value=None,
    )
    def test_open_collection_grid_without_device_shows_error(
        self,
        get_koreader_device,
        error_dialog,
    ):
        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        gui = types.SimpleNamespace(
            device_manager=types.SimpleNamespace(
                connected_device=None,
            ),
        )
        plugin.gui = gui

        plugin.open_collection_grid()

        get_koreader_device.assert_called_once_with(None)
        error_dialog.assert_called_once_with(
            gui,
            "KOReader Collections",
            "KOReader is not connected.",
            show=True,
        )

    @patch(
        "calibre_plugins.koreader_collections.action.CollectionGridDialog",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.KOReaderCollections._ensure_collection_column",
        return_value=False,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
        return_value=object(),
    )
    def test_open_collection_grid_aborts_when_column_invalid(
        self,
        get_koreader_device,
        ensure_collection_column,
        collection_grid_dialog,
    ):
        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = types.SimpleNamespace(
            current_db=types.SimpleNamespace(new_api=object()),
            device_manager=types.SimpleNamespace(connected_device=object()),
        )

        plugin.open_collection_grid()

        ensure_collection_column.assert_called_once()
        collection_grid_dialog.assert_not_called()

    @patch(
        "calibre_plugins.koreader_collections.action.KOReaderCollections._ensure_collection_column",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.CollectionGridDialog",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_device_book_index",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_calibre_state",
    )
    def test_open_collection_grid_accepts_scalar_authors(
        self,
        build_calibre_state,
        get_koreader_device,
        build_device_book_index,
        collection_grid_dialog,
        ensure_collection_column,
    ):
        db = unittest.mock.Mock()
        device = object()

        build_calibre_state.return_value = (
            {"Fiction": {1}},
            {
                1: {
                    "uuid": "book-1",
                    "collections": {"Fiction"},
                },
            },
        )
        get_koreader_device.return_value = device
        build_device_book_index.return_value = {
            "book-1": {
                "lpath": "books/book.epub",
            },
        }

        metadata = types.SimpleNamespace(
            title="Test Book",
            authors="Single Author",
        )
        db.get_metadata.return_value = metadata

        dialog = unittest.mock.Mock()
        collection_grid_dialog.return_value = dialog

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )

        plugin.gui = types.SimpleNamespace(
            current_db=types.SimpleNamespace(
                new_api=db,
            ),
            device_manager=types.SimpleNamespace(
                connected_device=object(),
            ),
        )

        plugin._build_grid_memberships = unittest.mock.Mock(
            return_value={1: {"Fiction"}},
        )

        plugin.open_collection_grid()

        collection_grid_dialog.assert_called_once()

        books = collection_grid_dialog.call_args.args[0]

        self.assertEqual(len(books), 1)
        self.assertEqual(books[0].book_id, 1)
        self.assertEqual(books[0].title, "Test Book")
        self.assertEqual(books[0].authors, "Single Author")

        dialog.exec.assert_called_once_with()

    def test_get_koreader_collections_returns_sets(self):
        device = unittest.mock.Mock()

        device._call_client.return_value = (
            "OK",
            {
                "collections": {
                    "Fiction": [
                        "book-a.epub",
                        "book-b.epub",
                    ],
                    "Empty": [],
                },
            },
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )

        result = plugin._get_koreader_collections(device)

        device._call_client.assert_called_once_with(
            "GET_COLLECTIONS",
            {},
            wait_for_response=True,
        )

        self.assertEqual(
            result,
            {
                "Fiction": {
                    "book-a.epub",
                    "book-b.epub",
                },
                "Empty": set(),
            },
        )

    def test_get_koreader_collections_rejects_failed_response(self):
        device = unittest.mock.Mock()

        device._call_client.return_value = (
            "ERROR",
            {"message": "something went wrong"},
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )

        with self.assertRaisesRegex(
            RuntimeError,
            "GET_COLLECTIONS failed",
        ):
            plugin._get_koreader_collections(device)

    def test_get_koreader_collections_rejects_non_dict_data(self):
        device = unittest.mock.Mock()

        device._call_client.return_value = (
            "OK",
            [],
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )

        with self.assertRaisesRegex(
            TypeError,
            "GET_COLLECTIONS returned invalid data",
        ):
            plugin._get_koreader_collections(device)

    def test_get_koreader_collections_rejects_invalid_collections_mapping(
        self,
    ):
        device = unittest.mock.Mock()

        device._call_client.return_value = (
            "OK",
            {
                "collections": [],
            },
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )

        with self.assertRaisesRegex(
            TypeError,
            "does not contain a valid collections mapping",
        ):
            plugin._get_koreader_collections(device)

    def test_get_koreader_collections_rejects_non_string_collection_name(
        self,
    ):
        device = unittest.mock.Mock()

        device._call_client.return_value = (
            "OK",
            {
                "collections": {
                    123: [],
                },
            },
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )

        with self.assertRaisesRegex(
            TypeError,
            "non-string collection name",
        ):
            plugin._get_koreader_collections(device)

    def test_get_koreader_collections_rejects_invalid_files(self):
        device = unittest.mock.Mock()

        device._call_client.return_value = (
            "OK",
            {
                "collections": {
                    "Fiction": "not-a-list",
                },
            },
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )

        with self.assertRaisesRegex(
            TypeError,
            "returned invalid files for collection",
        ):
            plugin._get_koreader_collections(device)

    def test_build_grid_memberships_ignores_unknown_book_id(self):
        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )

        result = plugin._build_grid_memberships(
            {"Fiction": {999}},
            {},
            {},
        )

        self.assertEqual(result, {})

    def test_build_grid_memberships_ignores_book_not_on_device(self):
        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )

        result = plugin._build_grid_memberships(
            {"Fiction": {1}},
            {
                1: {
                    "uuid": "book-1",
                    "collections": {"Fiction"},
                },
            },
            {},
        )

        self.assertEqual(result, {})

    @patch(
        "calibre_plugins.koreader_collections.action.error_dialog",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
        return_value=None,
    )
    def test_sync_collections_without_device(
        self,
        get_koreader_device,
        error_dialog,
    ):
        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )

        plugin.gui = types.SimpleNamespace(
            device_manager=types.SimpleNamespace(
                connected_device=object(),
            ),
        )

        plugin.sync_collections()

        get_koreader_device.assert_called_once_with(
            plugin.gui.device_manager.connected_device,
        )

        error_dialog.assert_called_once_with(
            plugin.gui,
            "KOReader Collections",
            "KOReader is not connected.",
            show=True,
        )

    def test_apply_grid_values_preserves_existing_collection_when_empty(self):
        calls = []

        class Database:
            def __init__(self):
                self.preferences = {}

            def pref(
                self,
                key,
            ):
                return self.preferences.get(key)

            def set_pref(
                self,
                key,
                value,
            ):
                self.preferences[key] = value

            def set_field(
                self,
                field,
                values,
                allow_case_change=False,
            ):
                calls.append(
                    (
                        field,
                        values,
                        allow_case_change,
                    )
                )

        db = Database()

        gui = types.SimpleNamespace(
            current_db=types.SimpleNamespace(
                new_api=db,
            ),
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui

        plugin._apply_grid_values(
            current_memberships={},
            collections={"Ciencia"},
        )

        self.assertEqual(
            calls,
            [
                (
                    COLLECTION_COLUMN_KEY,
                    {},
                    False,
                ),
            ],
        )

        self.assertEqual(
            db.preferences,
            {
                "koreader_collections_empty": ["Ciencia"],
            },
        )

    @patch(
        "calibre_plugins.koreader_collections.action.open_url",
    )
    def test_open_help_opens_repository_url(
        self,
        mock_open_url,
    ):
        class DummyQUrl:
            def __init__(self, url: str = ""):
                self.url = url

        fake_qt_core = types.SimpleNamespace(QUrl=DummyQUrl)

        with patch.dict(sys.modules, {"qt.core": fake_qt_core}):
            plugin = KOReaderCollections.__new__(
                KOReaderCollections,
            )
            plugin.open_help()

        mock_open_url.assert_called_once()
        called_qurl = mock_open_url.call_args.args[0]
        self.assertEqual(called_qurl.url, "https://github.com/robtekky/koco")


if __name__ == "__main__":
    unittest.main()
