import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


calibre_plugins = types.ModuleType("calibre_plugins")
calibre_plugins.__path__ = []

koreader_collections = types.ModuleType("calibre_plugins.koreader_collections")
koreader_collections.__path__ = [str(ROOT)]


sys.modules.setdefault(
    "calibre_plugins",
    calibre_plugins,
)

sys.modules.setdefault(
    "calibre_plugins.koreader_collections",
    koreader_collections,
)
