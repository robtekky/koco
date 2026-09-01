import unittest
from unittest.mock import patch

from calibre_plugins.koreader_collections.debug import debug_print


class TestDebugPrint(unittest.TestCase):
    @patch(
        "calibre_plugins.koreader_collections.debug.is_debug_enabled",
        return_value=False,
    )
    @patch("builtins.print")
    def test_does_not_print_when_debug_is_disabled(
        self,
        print_mock,
        debug_enabled_mock,
    ):
        debug_print(
            "hidden",
        )

        debug_enabled_mock.assert_called_once()
        print_mock.assert_not_called()

    @patch(
        "calibre_plugins.koreader_collections.debug.is_debug_enabled",
        return_value=True,
    )
    @patch("builtins.print")
    def test_prints_when_debug_is_enabled(
        self,
        print_mock,
        debug_enabled_mock,
    ):
        debug_print(
            "visible",
            flush=True,
        )

        debug_enabled_mock.assert_called_once()
        print_mock.assert_called_once_with(
            "visible",
            flush=True,
        )


if __name__ == "__main__":
    unittest.main()
