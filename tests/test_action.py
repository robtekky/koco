import sys
import types
import unittest
from unittest.mock import patch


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

    calibre_gui2.get_icons = lambda *_args, **_kwargs: None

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
    sys.modules.setdefault("qt", qt)
    sys.modules.setdefault("qt.core", qt_core)


_install_calibre_stubs()


from calibre_plugins.koreader_collections.action import KOReaderCollections
from calibre_plugins.koreader_collections.device import COLLECTION_PATH


class TestSyncCollections(unittest.TestCase):
    @patch(
        "calibre_plugins.koreader_collections.action.error_dialog",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.info_dialog",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.write_managed_collections_file",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.restore_collection_backup",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.write_text_file",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.backup_collection_file",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.apply_diff",
        return_value=["NEW COLLECTION CONTENT"],
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_diff",
        return_value={
            "Test Collection": {
                "added": {"book.epub"},
                "removed": set(),
            },
        },
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_koreader_state",
        return_value={},
    )
    @patch(
        "calibre_plugins.koreader_collections.action.parse_collection_file",
        return_value=(
            ["ORIGINAL COLLECTION CONTENT"],
            {},
        ),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.read_text_file",
        return_value="ORIGINAL COLLECTION CONTENT",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.has_collection_column",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_calibre_state",
        return_value=(
            {"Test Collection": set()},
            {},
        ),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_device_book_index",
        return_value={},
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_managed_collections",
        return_value={
            "collections": {"Test Collection"},
            "calibre_initialized": True,
        },
    )
    @patch(
        "calibre_plugins.koreader_collections.action.is_collection_column_created",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_excluded_collections",
        return_value=set(),
    )
    def test_restores_collection_when_write_verification_fails(
        self,
        get_excluded_collections,
        get_koreader_device,
        is_collection_column_created,
        get_managed_collections,
        build_device_book_index,
        build_calibre_state,
        has_collection_column,
        read_text_file,
        parse_collection_file,
        build_koreader_state,
        build_diff,
        apply_diff,
        backup_collection_file,
        write_text_file,
        restore_collection_backup,
        write_managed_collections_file,
        info_dialog,
        error_dialog,
    ):
        device = types.SimpleNamespace()
        db = types.SimpleNamespace()
        gui = types.SimpleNamespace(
            device_manager=types.SimpleNamespace(
                connected_device=device,
            ),
            current_db=types.SimpleNamespace(
                new_api=db,
            ),
        )

        get_koreader_device.return_value = device

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui

        def fail_collection_write(
            _device,
            path,
            _text,
        ):
            if path == COLLECTION_PATH:
                raise RuntimeError(
                    "Device file verification failed",
                )

        write_text_file.side_effect = fail_collection_write

        plugin.sync_collections()

        backup_collection_file.assert_called_once_with(
            device,
        )

        restore_collection_backup.assert_called_once_with(
            device,
        )

        write_text_file.assert_called_once_with(
            device,
            COLLECTION_PATH,
            "NEW COLLECTION CONTENT",
        )

        write_managed_collections_file.assert_not_called()

        error_dialog.assert_called_once()

        info_dialog.assert_not_called()

    @patch(
        "calibre_plugins.koreader_collections.action.error_dialog",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.info_dialog",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.write_managed_collections_file",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.restore_collection_backup",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.write_text_file",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.backup_collection_file",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.apply_diff",
        return_value=["NEW COLLECTION CONTENT"],
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_diff",
        return_value={
            "Test Collection": {
                "added": {"book.epub"},
                "removed": set(),
            },
        },
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_koreader_state",
        return_value={},
    )
    @patch(
        "calibre_plugins.koreader_collections.action.parse_collection_file",
        return_value=(
            ["ORIGINAL COLLECTION CONTENT"],
            {},
        ),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.read_text_file",
        return_value="ORIGINAL COLLECTION CONTENT",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.has_collection_column",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_calibre_state",
        return_value=(
            {"Test Collection": set()},
            {},
        ),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_device_book_index",
        return_value={},
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_managed_collections",
        return_value={
            "collections": {"Test Collection"},
            "calibre_initialized": True,
        },
    )
    @patch(
        "calibre_plugins.koreader_collections.action.is_collection_column_created",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_excluded_collections",
        return_value=set(),
    )
    def test_persists_managed_collections_after_successful_write(
        self,
        get_excluded_collections,
        get_koreader_device,
        is_collection_column_created,
        get_managed_collections,
        build_device_book_index,
        build_calibre_state,
        has_collection_column,
        read_text_file,
        parse_collection_file,
        build_koreader_state,
        build_diff,
        apply_diff,
        backup_collection_file,
        write_text_file,
        restore_collection_backup,
        write_managed_collections_file,
        info_dialog,
        error_dialog,
    ):
        device = types.SimpleNamespace()
        db = types.SimpleNamespace()
        gui = types.SimpleNamespace(
            device_manager=types.SimpleNamespace(
                connected_device=device,
            ),
            current_db=types.SimpleNamespace(
                new_api=db,
            ),
        )

        get_koreader_device.return_value = device

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui

        plugin.sync_collections()

        backup_collection_file.assert_called_once_with(
            device,
        )

        write_text_file.assert_called_once_with(
            device,
            COLLECTION_PATH,
            "NEW COLLECTION CONTENT",
        )

        write_managed_collections_file.assert_called_once_with(
            device,
            "../../koreader/settings/calibre-collections.json",
            {"Test Collection"},
            True,
        )

        restore_collection_backup.assert_not_called()

        error_dialog.assert_not_called()

        info_dialog.assert_called_once()

    @patch(
        "calibre_plugins.koreader_collections.action.error_dialog",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.info_dialog",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.write_managed_collections_file",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.restore_collection_backup",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.write_text_file",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.backup_collection_file",
        side_effect=RuntimeError(
            "Device file verification failed",
        ),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.apply_diff",
        return_value=["NEW COLLECTION CONTENT"],
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_diff",
        return_value={
            "Test Collection": {
                "added": {"book.epub"},
                "removed": set(),
            },
        },
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_koreader_state",
        return_value={},
    )
    @patch(
        "calibre_plugins.koreader_collections.action.parse_collection_file",
        return_value=(
            ["ORIGINAL COLLECTION CONTENT"],
            {},
        ),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.read_text_file",
        return_value="ORIGINAL COLLECTION CONTENT",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.has_collection_column",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_calibre_state",
        return_value=(
            {"Test Collection": set()},
            {},
        ),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_device_book_index",
        return_value={},
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_managed_collections",
        return_value={
            "collections": {"Test Collection"},
            "calibre_initialized": True,
        },
    )
    @patch(
        "calibre_plugins.koreader_collections.action.is_collection_column_created",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_excluded_collections",
        return_value=set(),
    )
    def test_does_not_write_collection_when_backup_fails(
        self,
        get_excluded_collections,
        get_koreader_device,
        is_collection_column_created,
        get_managed_collections,
        build_device_book_index,
        build_calibre_state,
        has_collection_column,
        read_text_file,
        parse_collection_file,
        build_koreader_state,
        build_diff,
        apply_diff,
        backup_collection_file,
        write_text_file,
        restore_collection_backup,
        write_managed_collections_file,
        info_dialog,
        error_dialog,
    ):
        device = types.SimpleNamespace()
        db = types.SimpleNamespace()
        gui = types.SimpleNamespace(
            device_manager=types.SimpleNamespace(
                connected_device=device,
            ),
            current_db=types.SimpleNamespace(
                new_api=db,
            ),
        )

        get_koreader_device.return_value = device

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui

        plugin.sync_collections()

        backup_collection_file.assert_called_once_with(
            device,
        )

        write_text_file.assert_not_called()

        restore_collection_backup.assert_not_called()

        write_managed_collections_file.assert_not_called()

        error_dialog.assert_called_once()

        info_dialog.assert_not_called()

    @patch(
        "calibre_plugins.koreader_collections.action.error_dialog",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.read_managed_collections_file",
        return_value=None,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.is_collection_column_created",
        return_value=False,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.has_collection_column",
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
        "calibre_plugins.koreader_collections.action.get_excluded_collections",
        return_value=set(),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
    )
    def test_stops_when_existing_column_is_not_owned_by_plugin(
        self,
        get_koreader_device,
        get_excluded_collections,
        build_calibre_state,
        build_device_book_index,
        has_collection_column,
        is_collection_column_created,
        read_managed_collections_file,
        error_dialog,
    ):
        device = types.SimpleNamespace()
        db = types.SimpleNamespace()
        gui = types.SimpleNamespace(
            device_manager=types.SimpleNamespace(
                connected_device=device,
            ),
            current_db=types.SimpleNamespace(
                new_api=db,
            ),
        )

        get_koreader_device.return_value = device

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui

        plugin.sync_collections()

        error_dialog.assert_called_once()

        read_managed_collections_file.assert_called_once()

    @patch(
        "calibre_plugins.koreader_collections.action.info_dialog",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.error_dialog",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.mark_collection_column_created",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.read_managed_collections_file",
        return_value={
            "collections": {"Test Collection"},
            "calibre_initialized": True,
        },
    )
    @patch(
        "calibre_plugins.koreader_collections.action.is_collection_column_created",
        return_value=False,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.has_collection_column",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_managed_collections",
        return_value={
            "collections": {"Test Collection"},
            "calibre_initialized": True,
        },
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_device_book_index",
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
        "calibre_plugins.koreader_collections.action.get_excluded_collections",
        return_value=set(),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.parse_collection_file",
        return_value=(
            [],
            {},
        ),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.read_text_file",
        return_value="IGNORED",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
    )
    def test_recognizes_legacy_column_from_managed_collections_file(
        self,
        get_koreader_device,
        read_text_file,
        parse_collection_file,
        get_excluded_collections,
        build_calibre_state,
        build_device_book_index,
        get_managed_collections,
        has_collection_column,
        is_collection_column_created,
        read_managed_collections_file,
        mark_collection_column_created,
        error_dialog,
        info_dialog,
    ):
        device = types.SimpleNamespace()
        db = types.SimpleNamespace()
        gui = types.SimpleNamespace(
            device_manager=types.SimpleNamespace(
                connected_device=device,
            ),
            current_db=types.SimpleNamespace(
                new_api=db,
            ),
        )

        get_koreader_device.return_value = device

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui

        plugin.sync_collections()

        mark_collection_column_created.assert_called_once()

        error_dialog.assert_not_called()

    @patch(
        "calibre_plugins.koreader_collections.action.error_dialog",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.is_collection_column_created",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.has_collection_column",
        return_value=False,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_calibre_state",
        return_value=(
            {},
            {},
        ),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_excluded_collections",
        return_value=set(),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
    )
    def test_stops_when_plugin_column_is_missing(
        self,
        get_koreader_device,
        get_excluded_collections,
        build_calibre_state,
        has_collection_column,
        is_collection_column_created,
        error_dialog,
    ):
        device = types.SimpleNamespace()
        db = types.SimpleNamespace()
        gui = types.SimpleNamespace(
            device_manager=types.SimpleNamespace(
                connected_device=device,
            ),
            current_db=types.SimpleNamespace(
                new_api=db,
            ),
        )

        get_koreader_device.return_value = device

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui

        plugin.sync_collections()

        error_dialog.assert_called_once()

    @patch(
        "calibre_plugins.koreader_collections.action.info_dialog",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.error_dialog",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.mark_collection_column_created",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.create_collection_column",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_managed_collections",
        return_value={
            "collections": {"Test Collection"},
            "calibre_initialized": False,
        },
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_koreader_state",
        return_value={},
    )
    @patch(
        "calibre_plugins.koreader_collections.action.parse_collection_file",
        return_value=(
            ["ORIGINAL COLLECTION CONTENT"],
            {
                "Test Collection": {
                    "files": {},
                    "settings_order": 1,
                    "start": 0,
                    "end": 0,
                },
            },
        ),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.read_text_file",
        return_value="ORIGINAL COLLECTION CONTENT",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.has_collection_column",
        return_value=False,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.is_collection_column_created",
        return_value=False,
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
        "calibre_plugins.koreader_collections.action.get_excluded_collections",
        return_value=set(),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
    )
    def test_first_installation_phase_one_creates_column_and_stops(
        self,
        get_koreader_device,
        get_excluded_collections,
        build_device_book_index,
        build_calibre_state,
        is_collection_column_created,
        has_collection_column,
        read_text_file,
        parse_collection_file,
        build_koreader_state,
        get_managed_collections,
        create_collection_column,
        mark_collection_column_created,
        error_dialog,
        info_dialog,
    ):
        device = types.SimpleNamespace()
        db = types.SimpleNamespace()
        gui = types.SimpleNamespace(
            device_manager=types.SimpleNamespace(
                connected_device=device,
            ),
            current_db=types.SimpleNamespace(
                new_api=db,
            ),
        )

        get_koreader_device.return_value = device

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui

        plugin.sync_collections()

        create_collection_column.assert_called_once_with(
            db,
            "KOReader Collections",
        )

        mark_collection_column_created.assert_called_once()

        get_managed_collections.assert_called_once_with(
            device,
            "../../koreader/settings/calibre-collections.json",
            {"Test Collection"},
            set(),
        )

        error_dialog.assert_not_called()

        info_dialog.assert_called_once()

    @patch(
        "calibre_plugins.koreader_collections.action.info_dialog",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.error_dialog",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.write_managed_collections_file",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.initialize_collection_values",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_managed_collections",
        return_value={
            "collections": {"Test Collection"},
            "calibre_initialized": False,
        },
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_koreader_state",
        return_value={},
    )
    @patch(
        "calibre_plugins.koreader_collections.action.parse_collection_file",
        return_value=(
            ["ORIGINAL COLLECTION CONTENT"],
            {
                "Test Collection": {
                    "files": {
                        "/mnt/us/koreader/books/book.epub": {
                            "index": 1,
                            "order": 1,
                        },
                    },
                    "settings_order": 1,
                    "start": 0,
                    "end": 0,
                },
            },
        ),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.read_text_file",
        return_value="ORIGINAL COLLECTION CONTENT",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.has_collection_column",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.is_collection_column_created",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_calibre_state",
        return_value=(
            {},
            {
                42: {
                    "id": 42,
                    "uuid": "book-uuid",
                    "collections": set(),
                },
            },
        ),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_device_book_index",
        return_value={
            "book-uuid": {
                "lpath": "/mnt/us/koreader/books/book.epub",
                "book": None,
            },
        },
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_excluded_collections",
        return_value=set(),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
    )
    def test_first_installation_phase_two_initializes_column(
        self,
        get_koreader_device,
        get_excluded_collections,
        build_device_book_index,
        build_calibre_state,
        is_collection_column_created,
        has_collection_column,
        read_text_file,
        parse_collection_file,
        build_koreader_state,
        get_managed_collections,
        initialize_collection_values,
        write_managed_collections_file,
        error_dialog,
        info_dialog,
    ):
        device = types.SimpleNamespace()
        db = types.SimpleNamespace()
        gui = types.SimpleNamespace(
            device_manager=types.SimpleNamespace(
                connected_device=device,
            ),
            current_db=types.SimpleNamespace(
                new_api=db,
            ),
        )

        get_koreader_device.return_value = device

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui

        plugin.sync_collections()

        initialize_collection_values.assert_called_once_with(
            db,
            {
                "Test Collection": {
                    "files": {
                        "/mnt/us/koreader/books/book.epub": {
                            "index": 1,
                            "order": 1,
                        },
                    },
                    "settings_order": 1,
                    "start": 0,
                    "end": 0,
                },
            },
            {
                42: {
                    "id": 42,
                    "uuid": "book-uuid",
                    "collections": set(),
                },
            },
            {
                "book-uuid": {
                    "lpath": "/mnt/us/koreader/books/book.epub",
                    "book": None,
                },
            },
            set(),
        )

        write_managed_collections_file.assert_called_once_with(
            device,
            "../../koreader/settings/calibre-collections.json",
            {"Test Collection"},
            True,
        )

        error_dialog.assert_not_called()

        info_dialog.assert_called_once()

    @patch(
        "calibre_plugins.koreader_collections.action.info_dialog",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.error_dialog",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.write_managed_collections_file",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.initialize_collection_values",
        return_value={},
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_managed_collections",
        return_value={
            "collections": {"Test Collection"},
            "calibre_initialized": False,
        },
    )
    @patch(
        "calibre_plugins.koreader_collections.action.build_koreader_state",
        return_value={},
    )
    @patch(
        "calibre_plugins.koreader_collections.action.parse_collection_file",
        return_value=(
            ["ORIGINAL COLLECTION CONTENT"],
            {
                "Test Collection": {
                    "files": {
                        "/mnt/us/koreader/books/book.epub": {
                            "index": 1,
                            "order": 1,
                        },
                    },
                    "settings_order": 1,
                    "start": 0,
                    "end": 0,
                },
            },
        ),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.read_text_file",
        return_value="ORIGINAL COLLECTION CONTENT",
    )
    @patch(
        "calibre_plugins.koreader_collections.action.has_collection_column",
        return_value=True,
    )
    @patch(
        "calibre_plugins.koreader_collections.action.is_collection_column_created",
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
        "calibre_plugins.koreader_collections.action.get_excluded_collections",
        return_value=set(),
    )
    @patch(
        "calibre_plugins.koreader_collections.action.get_koreader_device",
    )
    def test_phase_two_does_not_mark_empty_initialization_as_complete(
        self,
        get_koreader_device,
        get_excluded_collections,
        build_device_book_index,
        build_calibre_state,
        is_collection_column_created,
        has_collection_column,
        read_text_file,
        parse_collection_file,
        build_koreader_state,
        get_managed_collections,
        initialize_collection_values,
        write_managed_collections_file,
        error_dialog,
        info_dialog,
    ):
        device = types.SimpleNamespace()
        db = types.SimpleNamespace()
        gui = types.SimpleNamespace(
            device_manager=types.SimpleNamespace(
                connected_device=device,
            ),
            current_db=types.SimpleNamespace(
                new_api=db,
            ),
        )

        get_koreader_device.return_value = device

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui

        plugin.sync_collections()

        initialize_collection_values.assert_called_once()

        write_managed_collections_file.assert_not_called()

        error_dialog.assert_not_called()

        info_dialog.assert_called_once()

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
        )

        plugin = KOReaderCollections.__new__(
            KOReaderCollections,
        )
        plugin.gui = gui

        dialog = types.SimpleNamespace(
            exec=unittest.mock.Mock(),
        )

        collection_grid_dialog.return_value = dialog

        plugin.open_collection_grid()

        build_calibre_state.assert_called_once_with(
            db,
        )

        collection_grid_dialog.assert_called_once()

        books, collections, callback = collection_grid_dialog.call_args.args

        self.assertEqual(
            collections,
            {
                "Fantasía",
                "Historia",
            },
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

        self.assertEqual(
            callback.__self__,
            plugin,
        )

        self.assertEqual(
            callback.__func__,
            plugin._apply_grid_values.__func__,
        )

        dialog.exec.assert_called_once_with()

    def test_apply_grid_values_writes_only_koreader_column(self):
        calls = []

        class Database:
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

        values = {
            1: (
                "Fantasía",
                "Historia",
            ),
            2: ("Terror",),
        }

        plugin._apply_grid_values(
            values,
        )

        self.assertEqual(
            calls,
            [
                (
                    "#koreader_collections",
                    values,
                    False,
                ),
            ],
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


if __name__ == "__main__":
    unittest.main()
