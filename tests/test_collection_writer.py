import unittest

from calibre_plugins.koreader_collections.collection_writer import (
    apply_diff,
    create_collection_block,
    insert_books_into_collection_block,
    remove_books_from_collection_block,
)


def make_collection_block(
    files,
    settings_order=105,
):
    lines = [
        '    ["TEST"] = {\n',
    ]

    for index, (path, order) in enumerate(files, start=1):
        lines.extend(
            [
                f"        [{index}] = {{\n",
                f'            ["file"] = "{path}",\n',
                f'            ["order"] = {order},\n',
                "        },\n",
            ]
        )

    lines.extend(
        [
            '        ["settings"] = {\n',
            f'            ["order"] = {settings_order},\n',
            "        },\n",
            "    },\n",
        ]
    )

    return lines


class TestRemoveBooksFromCollectionBlock(unittest.TestCase):
    def test_remove_first_book_renumbers_remaining_indexes(self):
        block = make_collection_block(
            [
                ("/book-1.epub", 1),
                ("/book-2.epub", 2),
                ("/book-3.epub", 3),
            ],
        )

        result = remove_books_from_collection_block(
            block,
            {"/book-1.epub"},
        )

        self.assertIn(
            "        [1] = {\n",
            result,
        )
        self.assertIn(
            "        [2] = {\n",
            result,
        )
        self.assertNotIn(
            "        [3] = {\n",
            result,
        )

        text = "".join(result)

        self.assertIn(
            '["file"] = "/book-2.epub"',
            text,
        )
        self.assertIn(
            '["order"] = 2',
            text,
        )
        self.assertIn(
            '["file"] = "/book-3.epub"',
            text,
        )
        self.assertIn(
            '["order"] = 3',
            text,
        )

    def test_remove_middle_book_compacts_indexes(self):
        block = make_collection_block(
            [
                ("/book-1.epub", 10),
                ("/book-2.epub", 20),
                ("/book-3.epub", 30),
            ],
        )

        result = remove_books_from_collection_block(
            block,
            {"/book-2.epub"},
        )

        text = "".join(result)

        self.assertIn(
            "        [1] = {\n",
            text,
        )
        self.assertIn(
            "        [2] = {\n",
            text,
        )
        self.assertNotIn(
            "        [3] = {\n",
            text,
        )

        self.assertIn(
            '["file"] = "/book-1.epub"',
            text,
        )
        self.assertIn(
            '["file"] = "/book-3.epub"',
            text,
        )
        self.assertIn(
            '["order"] = 10',
            text,
        )
        self.assertIn(
            '["order"] = 30',
            text,
        )

    def test_remove_all_books_preserves_settings(self):
        block = make_collection_block(
            [
                ("/book-1.epub", 1),
                ("/book-2.epub", 2),
            ],
            settings_order=107,
        )

        result = remove_books_from_collection_block(
            block,
            {"/book-1.epub", "/book-2.epub"},
        )

        text = "".join(result)

        self.assertNotIn(
            '["file"]',
            text,
        )
        self.assertIn(
            '["settings"] = {\n',
            text,
        )
        self.assertIn(
            '["order"] = 107',
            text,
        )


class TestInsertBooksIntoCollectionBlock(unittest.TestCase):
    def test_insert_into_empty_collection(self):
        block = make_collection_block([])

        result = insert_books_into_collection_block(
            block,
            {"/book-1.epub"},
        )

        text = "".join(result)

        self.assertIn(
            "        [1] = {\n",
            text,
        )
        self.assertIn(
            '["file"] = "/book-1.epub"',
            text,
        )
        self.assertIn(
            '["order"] = 1',
            text,
        )

    def test_insert_after_existing_books(self):
        block = make_collection_block(
            [
                ("/book-1.epub", 4),
                ("/book-2.epub", 9),
            ],
        )

        result = insert_books_into_collection_block(
            block,
            {"/book-3.epub"},
        )

        text = "".join(result)

        self.assertIn(
            "        [3] = {\n",
            text,
        )
        self.assertIn(
            '["file"] = "/book-3.epub"',
            text,
        )
        self.assertIn(
            '["order"] = 10',
            text,
        )

        self.assertIn(
            '["order"] = 105',
            text,
        )

    def test_insert_after_removal_uses_current_block(self):
        block = make_collection_block(
            [
                ("/book-1.epub", 1),
                ("/book-2.epub", 2),
                ("/book-3.epub", 3),
            ],
        )

        block = remove_books_from_collection_block(
            block,
            {"/book-1.epub"},
        )

        result = insert_books_into_collection_block(
            block,
            {"/book-4.epub"},
        )

        text = "".join(result)

        self.assertIn(
            "        [3] = {\n",
            text,
        )
        self.assertIn(
            '["file"] = "/book-4.epub"',
            text,
        )
        self.assertIn(
            '["order"] = 4',
            text,
        )

        self.assertNotIn(
            "        [4] = {\n",
            text,
        )


class TestCreateCollectionBlock(unittest.TestCase):
    def test_create_multiple_books(self):
        result = create_collection_block(
            "TEST",
            {
                "/book-b.epub",
                "/book-a.epub",
            },
            108,
        )

        text = "".join(result)

        self.assertIn(
            '["file"] = "/book-a.epub"',
            text,
        )
        self.assertIn(
            '["file"] = "/book-b.epub"',
            text,
        )
        self.assertIn(
            '["order"] = 108',
            text,
        )


class TestApplyDiff(unittest.TestCase):
    def test_combined_remove_and_add(self):
        text = """\
return {
    ["TEST"] = {
        [1] = {
            ["file"] = "/book-1.epub",
            ["order"] = 1,
        },
        ["settings"] = {
            ["order"] = 105,
        },
    },
}
"""

        lines = text.splitlines(keepends=True)

        collections = {
            "TEST": {
                "files": {
                    "/book-1.epub": {
                        "index": 1,
                        "order": 1,
                    },
                },
                "settings_order": 105,
                "start": 1,
                "end": 6,
            },
        }

        diff = {
            "TEST": {
                "added": {"/book-2.epub"},
                "removed": {"/book-1.epub"},
            },
        }

        result = apply_diff(
            lines,
            collections,
            diff,
        )

        result_text = "".join(result)

        self.assertIn(
            "[1] = {",
            result_text,
        )
        self.assertIn(
            '["file"] = "/book-2.epub"',
            result_text,
        )
        self.assertNotIn(
            '["file"] = "/book-1.epub"',
            result_text,
        )
        self.assertIn(
            '["order"] = 1',
            result_text,
        )
        self.assertIn(
            '["order"] = 105',
            result_text,
        )

    def test_new_collection(self):
        text = """\
return {
}
"""

        lines = text.splitlines(keepends=True)

        result = apply_diff(
            lines,
            {},
            {
                "NEW": {
                    "added": {"/new-book.epub"},
                    "removed": set(),
                },
            },
        )

        result_text = "".join(result)

        self.assertIn(
            '["NEW"] = {',
            result_text,
        )
        self.assertIn(
            '["file"] = "/new-book.epub"',
            result_text,
        )
        self.assertIn(
            '["order"] = 1',
            result_text,
        )


if __name__ == "__main__":
    unittest.main()
