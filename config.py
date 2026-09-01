from calibre.utils.config import JSONConfig
from qt.core import (
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

prefs = JSONConfig(
    "plugins/koreader_collections",
)

prefs.defaults["excluded_collections"] = []
prefs.defaults["collection_column_name"] = "KOReader Collections"
prefs.defaults["collection_column_created"] = False


def get_collection_column_name() -> str:
    column_name = str(prefs["collection_column_name"]).strip()

    return column_name or "KOReader Collections"


def is_collection_column_created() -> bool:
    return bool(prefs["collection_column_created"])


def mark_collection_column_created() -> None:
    prefs["collection_column_created"] = True


def reset_collection_column_created() -> None:
    prefs["collection_column_created"] = False


class ConfigWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        layout = QVBoxLayout(self)

        layout.addWidget(
            QLabel(
                "Calibre column heading:",
            ),
        )

        self.column_name = QLineEdit(
            get_collection_column_name(),
        )

        layout.addWidget(
            self.column_name,
        )

        layout.addWidget(
            QLabel(
                "KOReader collections to ignore:",
            ),
        )

        self.collections = QListWidget(self)

        for collection_name in sorted(
            prefs["excluded_collections"],
            key=str.casefold,
        ):
            self.collections.addItem(
                collection_name,
            )

        layout.addWidget(
            self.collections,
        )

        buttons = QHBoxLayout()

        add_button = QPushButton("Add")
        remove_button = QPushButton("Remove")

        buttons.addWidget(add_button)
        buttons.addWidget(remove_button)

        layout.addLayout(buttons)

        add_button.clicked.connect(
            self.add_collection,
        )

        remove_button.clicked.connect(
            self.remove_collection,
        )

    def add_collection(self):
        text, ok = QInputDialog.getText(
            self,
            "Add excluded collection",
            "Collection name:",
        )

        if not ok:
            return

        text = text.strip()

        if not text:
            return

        existing = {
            self.collections.item(index).text()
            for index in range(
                self.collections.count(),
            )
        }

        if text in existing:
            return

        self.collections.addItem(
            text,
        )

    def remove_collection(self):
        for item in self.collections.selectedItems():
            self.collections.takeItem(
                self.collections.row(item),
            )

    def save_settings(self):
        column_name = self.column_name.text().strip()

        if column_name:
            prefs["collection_column_name"] = column_name

        prefs["excluded_collections"] = sorted(
            {
                self.collections.item(index).text().strip()
                for index in range(
                    self.collections.count(),
                )
                if self.collections.item(index).text().strip()
            },
            key=str.casefold,
        )


def get_excluded_collections():
    return {
        str(collection_name).strip()
        for collection_name in prefs["excluded_collections"]
        if str(collection_name).strip()
    }
