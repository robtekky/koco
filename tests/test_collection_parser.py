import unittest

from calibre_plugins.koreader_collections.collection_parser import (
    find_matching_brace,
    parse_collection_file,
)


class TestFindMatchingBrace(unittest.TestCase):
    def test_simple_block(self):
        lines = [
            "{\n",
            "    [1] = {\n",
            "        ['x'] = 'y',\n",
            "    },\n",
            "}\n",
        ]

        self.assertEqual(
            find_matching_brace(lines, 0),
            4,
        )

    def test_braces_inside_strings_are_ignored(self):
        lines = [
            "{\n",
            '    ["text"] = "{ not a brace }",\n',
            "}\n",
        ]

        self.assertEqual(
            find_matching_brace(lines, 0),
            2,
        )

    def test_missing_closing_brace(self):
        lines = [
            "{\n",
            "    [1] = {\n",
        ]

        with self.assertRaisesRegex(
            ValueError,
            "No matching closing brace",
        ):
            find_matching_brace(lines, 0)


class TestParseCollectionFile(unittest.TestCase):
    def test_single_book(self):
        text = """\
return {
    ["TEST"] = {
        [1] = {
            ["file"] = "/mnt/us/koreader/books/book.epub",
            ["order"] = 7,
        },
        ["settings"] = {
            ["filter"] = {},
            ["order"] = 105,
        },
    },
}
"""

        lines, collections = parse_collection_file(text)

        self.assertEqual(
            len(lines),
            12,
        )

        self.assertEqual(
            set(collections),
            {"TEST"},
        )

        data = collections["TEST"]

        self.assertEqual(
            data["files"],
            {
                "/mnt/us/koreader/books/book.epub": {
                    "index": 1,
                    "order": 7,
                },
            },
        )

        self.assertEqual(
            data["settings_order"],
            105,
        )

    def test_empty_collection(self):
        text = """\
return {
    ["TEST"] = {
        ["settings"] = {
            ["filter"] = {},
            ["order"] = 107,
        },
    },
}
"""

        _, collections = parse_collection_file(text)

        self.assertEqual(
            collections["TEST"]["files"],
            {},
        )

        self.assertEqual(
            collections["TEST"]["settings_order"],
            107,
        )

    def test_non_contiguous_indexes_are_preserved(self):
        text = """\
return {
    ["TEST"] = {
        [2] = {
            ["file"] = "/book-a.epub",
            ["order"] = 10,
        },
        [5] = {
            ["file"] = "/book-b.epub",
            ["order"] = 20,
        },
        ["settings"] = {
            ["order"] = 105,
        },
    },
}
"""

        _, collections = parse_collection_file(text)

        files = collections["TEST"]["files"]

        self.assertEqual(
            files["/book-a.epub"]["index"],
            2,
        )

        self.assertEqual(
            files["/book-a.epub"]["order"],
            10,
        )

        self.assertEqual(
            files["/book-b.epub"]["index"],
            5,
        )

        self.assertEqual(
            files["/book-b.epub"]["order"],
            20,
        )

    def test_book_order_is_independent_from_index(self):
        text = """\
return {
    ["TEST"] = {
        [1] = {
            ["file"] = "/book-a.epub",
            ["order"] = 4,
        },
        [2] = {
            ["file"] = "/book-b.epub",
            ["order"] = 3,
        },
        ["settings"] = {
            ["order"] = 105,
        },
    },
}
"""

        _, collections = parse_collection_file(text)

        files = collections["TEST"]["files"]

        self.assertEqual(
            files["/book-a.epub"],
            {
                "index": 1,
                "order": 4,
            },
        )

        self.assertEqual(
            files["/book-b.epub"],
            {
                "index": 2,
                "order": 3,
            },
        )

    def test_multiple_collections(self):
        text = """\
return {
    ["First"] = {
        [1] = {
            ["file"] = "/first.epub",
            ["order"] = 1,
        },
        ["settings"] = {
            ["order"] = 101,
        },
    },
    ["Second"] = {
        ["settings"] = {
            ["order"] = 102,
        },
    },
}
"""

        _, collections = parse_collection_file(text)

        self.assertEqual(
            set(collections),
            {"First", "Second"},
        )

        self.assertEqual(
            collections["First"]["settings_order"],
            101,
        )

        self.assertEqual(
            collections["Second"]["files"],
            {},
        )

    def test_missing_return_table(self):
        text = """\
local collections = {}
"""

        with self.assertRaisesRegex(
            ValueError,
            "Could not find 'return {'",
        ):
            parse_collection_file(text)


if __name__ == "__main__":
    unittest.main()
