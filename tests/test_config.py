import sys
import types
import unittest


def _install_qt_stubs():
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

        def clicked(self):
            return self

    class QPushButton:
        def __init__(self, *args, **kwargs):
            pass

        class _Signal:
            def connect(self, *args, **kwargs):
                pass

        clicked = _Signal()

    class QInputDialog:
        @staticmethod
        def getText(*args, **kwargs):
            return "", False

    class QLineEdit:
        def __init__(self, text=""):
            self._text = text

        def text(self):
            return self._text

        def setText(self, text):
            self._text = text

    class QListWidget:
        def __init__(self, *args, **kwargs):
            self._items = []

        def addItem(self, text):
            self._items.append(text)

        def selectedItems(self):
            return []

        def takeItem(self, index):
            self._items.pop(index)

        def row(self, item):
            return self._items.index(item)

        def count(self):
            return len(self._items)

        def item(self, index):
            return _ListItem(
                self._items[index],
            )

    class _ListItem:
        def __init__(self, text):
            self._text = text

        def text(self):
            return self._text

    qt_core.QHBoxLayout = DummyQtWidget
    qt_core.QInputDialog = QInputDialog
    qt_core.QLabel = DummyQtWidget
    qt_core.QLineEdit = QLineEdit
    qt_core.QListWidget = QListWidget
    qt_core.QPushButton = QPushButton
    qt_core.QVBoxLayout = DummyQtWidget
    qt_core.QWidget = QWidget

    sys.modules["qt"] = qt
    sys.modules["qt.core"] = qt_core


def _install_calibre_stubs():
    calibre = types.ModuleType("calibre")
    calibre.__path__ = []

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

    sys.modules.setdefault("calibre", calibre)
    sys.modules.setdefault("calibre.utils", calibre_utils)
    sys.modules.setdefault(
        "calibre.utils.config",
        calibre_utils_config,
    )


_install_calibre_stubs()
_install_qt_stubs()


import importlib

from calibre_plugins.koreader_collections import config

config = importlib.reload(config)

ConfigWidget = config.ConfigWidget
get_collection_column_name = config.get_collection_column_name
is_collection_column_created = config.is_collection_column_created
mark_collection_column_created = config.mark_collection_column_created
prefs = config.prefs


class TestCollectionColumnPreferences(unittest.TestCase):
    def setUp(self):
        prefs.pop(
            "collection_column_name",
            None,
        )
        prefs.pop(
            "collection_column_created",
            None,
        )

    def test_collection_column_name_defaults_to_standard_name(self):
        self.assertEqual(
            get_collection_column_name(),
            "KOReader Collections",
        )

    def test_collection_column_name_is_configurable(self):
        prefs["collection_column_name"] = "Colecciones de KOReader"

        self.assertEqual(
            get_collection_column_name(),
            "Colecciones de KOReader",
        )

    def test_empty_collection_column_name_uses_standard_name(self):
        prefs["collection_column_name"] = "   "

        self.assertEqual(
            get_collection_column_name(),
            "KOReader Collections",
        )

    def test_collection_column_is_not_marked_as_created_by_default(self):
        self.assertFalse(
            is_collection_column_created(),
        )

    def test_collection_column_can_be_marked_as_created(self):
        mark_collection_column_created()

        self.assertTrue(
            is_collection_column_created(),
        )


class TestConfigWidget(unittest.TestCase):
    def setUp(self):
        prefs.pop(
            "collection_column_name",
            None,
        )
        prefs.pop(
            "collection_column_created",
            None,
        )

    def test_shows_default_collection_column_name(self):
        widget = ConfigWidget()

        self.assertEqual(
            widget.column_name.text(),
            "KOReader Collections",
        )

    def test_shows_configured_collection_column_name(self):
        prefs["collection_column_name"] = "Colecciones de KOReader"

        widget = ConfigWidget()

        self.assertEqual(
            widget.column_name.text(),
            "Colecciones de KOReader",
        )

    def test_save_settings_stores_collection_column_name(self):
        widget = ConfigWidget()

        widget.column_name.setText(
            "Colecciones de KOReader",
        )

        widget.save_settings()

        self.assertEqual(
            prefs["collection_column_name"],
            "Colecciones de KOReader",
        )

    def test_save_settings_ignores_empty_collection_column_name(self):
        prefs["collection_column_name"] = "KOReader Collections"

        widget = ConfigWidget()

        widget.column_name.setText("   ")

        widget.save_settings()

        self.assertEqual(
            prefs["collection_column_name"],
            "KOReader Collections",
        )


if __name__ == "__main__":
    unittest.main()
