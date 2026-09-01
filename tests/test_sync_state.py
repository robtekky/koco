import unittest
from types import SimpleNamespace
from unittest.mock import patch

from calibre_plugins.koreader_collections.sync_state import (
    build_diff,
    build_koreader_state,
    build_managed_book_index,
)


class FakeDB:
    def __init__(self, books):
        self.books = books
        self.field_metadata = {
            "#koreader_collections": {},
        }

    def all_book_ids(self):
        return list(self.books)

    def get_metadata(
        self,
        book_id,
        get_cover,
        get_user_categories,
        cover_as_data,
    ):
        _ = (
            get_cover,
            get_user_categories,
            cover_as_data,
        )

        return SimpleNamespace(
            uuid=self.books[book_id]["uuid"],
        )

    def field_for(
        self,
        column,
        book_id,
        default_value,
    ):
        _ = column

        return self.books[book_id].get(
            "collections",
            default_value,
        )


class TestBuildKoreaderState(unittest.TestCase):
    def test_preserves_index_and_order(self):
        collections = {
            "TEST": {
                "files": {
                    "/mnt/us/koreader/books/a.epub": {
                        "index": 3,
                        "order": 7,
                    },
                    "/mnt/us/koreader/books/b.epub": {
                        "index": 5,
                        "order": 2,
                    },
                },
                "settings_order": 105,
            },
        }

        result = build_koreader_state(collections)

        self.assertEqual(
            result["TEST"]["files"]["/mnt/us/koreader/books/a.epub"],
            {
                "path": "/mnt/us/koreader/books/a.epub",
                "index": 3,
                "order": 7,
            },
        )

        self.assertEqual(
            result["TEST"]["files"]["/mnt/us/koreader/books/b.epub"],
            {
                "path": "/mnt/us/koreader/books/b.epub",
                "index": 5,
                "order": 2,
            },
        )

        self.assertEqual(
            result["TEST"]["settings_order"],
            105,
        )

    def test_empty_collection(self):
        collections = {
            "TEST": {
                "files": {},
                "settings_order": 107,
            },
        }

        result = build_koreader_state(collections)

        self.assertEqual(
            result["TEST"]["files"],
            {},
        )


class TestBuildManagedBookIndex(unittest.TestCase):
    def test_resolves_calibre_book_to_koreader_lpath(self):
        calibre_books = {
            1: {
                "uuid": "uuid-1",
                "collections": {"Books"},
            },
            2: {
                "uuid": "uuid-2",
                "collections": {"Science"},
            },
        }

        device_books = {
            "uuid-1": {
                "lpath": "/mnt/us/koreader/books/book-one.epub",
            },
        }

        result = build_managed_book_index(
            calibre_books,
            device_books,
        )

        self.assertEqual(
            result,
            {
                "/mnt/us/koreader/books/book-one.epub": {
                    "book_id": 1,
                    "uuid": "uuid-1",
                    "path": "/mnt/us/koreader/books/book-one.epub",
                    "collections": {"Books"},
                },
            },
        )

    @patch(
        "calibre_plugins.koreader_collections.sync_state.collection_book_path",
        side_effect=lambda lpath: f"CANONICAL/{lpath}",
    )
    def test_uses_canonical_collection_book_path(
        self,
        collection_book_path_mock,
    ):
        calibre_books = {
            1: {
                "uuid": "uuid-1",
                "collections": {"Books"},
            },
        }

        device_books = {
            "uuid-1": {
                "lpath": "book-one.epub",
            },
        }

        result = build_managed_book_index(
            calibre_books,
            device_books,
        )

        self.assertIn(
            "CANONICAL/book-one.epub",
            result,
        )

        collection_book_path_mock.assert_called_once_with(
            "book-one.epub",
        )


class TestBuildDiff(unittest.TestCase):
    def test_no_difference(self):
        calibre_books = {
            1: {
                "uuid": "uuid-1",
                "collections": {"Books"},
            },
        }

        device_books = {
            "uuid-1": {
                "lpath": "book-one.epub",
            },
        }

        koreader_state = {
            "Books": {
                "files": {
                    "/mnt/us/koreader/books/book-one.epub": {
                        "path": "/mnt/us/koreader/books/book-one.epub",
                        "index": 1,
                        "order": 1,
                    },
                },
                "settings_order": 105,
            },
        }

        result = build_diff(
            {"Books": {1}},
            {"Books"},
            calibre_books,
            device_books,
            koreader_state,
            set(),
        )

        self.assertEqual(
            result,
            {},
        )

    def test_detects_added_book(self):
        calibre_books = {
            1: {
                "uuid": "uuid-1",
                "collections": {"Books"},
            },
        }

        device_books = {
            "uuid-1": {
                "lpath": "book-one.epub",
            },
        }

        result = build_diff(
            {"Books": {1}},
            {"Books"},
            calibre_books,
            device_books,
            {
                "Books": {
                    "files": {},
                    "settings_order": 105,
                },
            },
            set(),
        )

        self.assertEqual(
            result,
            {
                "Books": {
                    "added": {
                        "/mnt/us/koreader/books/book-one.epub",
                    },
                    "removed": set(),
                },
            },
        )

    def test_detects_removed_book(self):
        calibre_books = {
            1: {
                "uuid": "uuid-1",
                "collections": set(),
            },
        }

        device_books = {
            "uuid-1": {
                "lpath": "book-one.epub",
            },
        }

        result = build_diff(
            set(),
            {"Books"},
            calibre_books,
            device_books,
            {
                "Books": {
                    "files": {
                        "/mnt/us/koreader/books/book-one.epub": {
                            "path": "/mnt/us/koreader/books/book-one.epub",
                            "index": 1,
                            "order": 4,
                        },
                    },
                    "settings_order": 105,
                },
            },
            set(),
        )

        self.assertEqual(
            result,
            {
                "Books": {
                    "added": set(),
                    "removed": {
                        "/mnt/us/koreader/books/book-one.epub",
                    },
                },
            },
        )

    def test_detects_add_and_remove(self):
        calibre_books = {
            1: {
                "uuid": "uuid-1",
                "collections": {"Books"},
            },
            2: {
                "uuid": "uuid-2",
                "collections": set(),
            },
        }

        device_books = {
            "uuid-1": {
                "lpath": "new-book.epub",
            },
            "uuid-2": {
                "lpath": "old-book.epub",
            },
        }

        result = build_diff(
            {"Books": {1}},
            {"Books"},
            calibre_books,
            device_books,
            {
                "Books": {
                    "files": {
                        "/mnt/us/koreader/books/old-book.epub": {
                            "path": "/mnt/us/koreader/books/old-book.epub",
                            "index": 1,
                            "order": 8,
                        },
                    },
                    "settings_order": 105,
                },
            },
            set(),
        )

        self.assertEqual(
            result,
            {
                "Books": {
                    "added": {
                        "/mnt/us/koreader/books/new-book.epub",
                    },
                    "removed": {
                        "/mnt/us/koreader/books/old-book.epub",
                    },
                },
            },
        )

    def test_ignores_books_not_on_device(self):
        calibre_books = {
            1: {
                "uuid": "uuid-1",
                "collections": {"Books"},
            },
        }

        result = build_diff(
            {"Books": {1}},
            {"Books"},
            calibre_books,
            {},
            {},
            set(),
        )

        self.assertEqual(
            result,
            {},
        )

    def test_ignores_excluded_collection(self):
        calibre_books = {
            1: {
                "uuid": "uuid-1",
                "collections": {"Terror"},
            },
        }

        device_books = {
            "uuid-1": {
                "lpath": "book-one.epub",
            },
        }

        result = build_diff(
            {"Terror": {1}},
            {"Terror"},
            calibre_books,
            device_books,
            {
                "Terror": {
                    "files": {},
                    "settings_order": 106,
                },
            },
            {"Terror"},
        )

        self.assertEqual(
            result,
            {},
        )

    def test_managed_empty_collection_is_compared(self):
        calibre_books = {
            1: {
                "uuid": "uuid-1",
                "collections": set(),
            },
        }

        device_books = {
            "uuid-1": {
                "lpath": "book-one.epub",
            },
        }

        result = build_diff(
            set(),
            {"Books"},
            calibre_books,
            device_books,
            {
                "Books": {
                    "files": {
                        "/mnt/us/koreader/books/book-one.epub": {
                            "path": "/mnt/us/koreader/books/book-one.epub",
                            "index": 1,
                            "order": 1,
                        },
                    },
                    "settings_order": 105,
                },
            },
            set(),
        )

        self.assertEqual(
            result["Books"]["removed"],
            {
                "/mnt/us/koreader/books/book-one.epub",
            },
        )

    def test_book_can_belong_to_multiple_collections(self):
        calibre_books = {
            1: {
                "uuid": "uuid-1",
                "collections": {
                    "Books",
                    "Science",
                },
            },
        }

        device_books = {
            "uuid-1": {
                "lpath": "book-one.epub",
            },
        }

        result = build_diff(
            {
                "Books": {1},
                "Science": {1},
            },
            {
                "Books",
                "Science",
            },
            calibre_books,
            device_books,
            {
                "Books": {
                    "files": {},
                    "settings_order": 105,
                },
                "Science": {
                    "files": {},
                    "settings_order": 106,
                },
            },
            set(),
        )

        self.assertEqual(
            result,
            {
                "Books": {
                    "added": {
                        "/mnt/us/koreader/books/book-one.epub",
                    },
                    "removed": set(),
                },
                "Science": {
                    "added": {
                        "/mnt/us/koreader/books/book-one.epub",
                    },
                    "removed": set(),
                },
            },
        )


if __name__ == "__main__":
    unittest.main()
