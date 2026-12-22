from typing import ClassVar

from calibre.customize import InterfaceActionBase


class KOReaderCollectionsPlugin(InterfaceActionBase):
    name = "KOReader Collections"
    description = "Synchronize KOReader collections with Calibre"
    supported_platforms: ClassVar[list[str]] = ["linux", "osx", "windows"]
    author = "Roberto V."
    version = (1, 0, 0)

    actual_plugin = "calibre_plugins.koreader_collections.action:KOReaderCollections"

    def is_customizable(self):
        return True

    def config_widget(self):
        from .config import ConfigWidget

        return ConfigWidget()

    def save_settings(self, config_widget):
        config_widget.save_settings()
