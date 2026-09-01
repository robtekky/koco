import unittest

from calibre_plugins.koreader_collections.output import format_diff


class TestFormatDiff(unittest.TestCase):
    def test_empty_diff(self):
        result = format_diff({})

        self.assertEqual(
            result,
            "\n".join(
                [
                    "KOReader COLLECTION DIFF",
                    "",
                    "Source:",
                    "  KOReader: collection.lua",
                    "  Calibre:  #koreader_collections",
                    "",
                    "Book identity:",
                    "  Calibre UUID -> device lpath",
                    "",
                    "=" * 72,
                    "NO DIFFERENCES",
                    "",
                    "KOReader and Calibre have identical",
                    "collection membership for managed books.",
                ]
            ),
        )

    def test_formats_additions_and_removals(self):
        diff = {
            "Books": {
                "added": {
                    "/mnt/us/koreader/books/New Book.epub",
                },
                "removed": {
                    "/mnt/us/koreader/books/Old Book.epub",
                },
            },
        }

        result = format_diff(diff)

        self.assertIn(
            "[Books]",
            result,
        )

        self.assertIn(
            "+ New Book.epub",
            result,
        )

        self.assertIn(
            "- Old Book.epub",
            result,
        )

        self.assertIn(
            "Added   : 1",
            result,
        )

        self.assertIn(
            "Removed : 1",
            result,
        )

    def test_collections_are_sorted_case_insensitively(self):
        diff = {
            "zeta": {
                "added": set(),
                "removed": {
                    "/zeta.epub",
                },
            },
            "Alpha": {
                "added": {
                    "/alpha.epub",
                },
                "removed": set(),
            },
        }

        result = format_diff(diff)

        self.assertLess(
            result.index("[Alpha]"),
            result.index("[zeta]"),
        )

    def test_books_are_sorted_case_insensitively(self):
        diff = {
            "Books": {
                "added": {
                    "/mnt/us/koreader/books/b.epub",
                    "/mnt/us/koreader/books/A.epub",
                },
                "removed": set(),
            },
        }

        result = format_diff(diff)

        self.assertLess(
            result.index("+ A.epub"),
            result.index("+ b.epub"),
        )


if __name__ == "__main__":
    unittest.main()
