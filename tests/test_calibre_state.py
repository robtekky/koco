import unittest
from types import SimpleNamespace

from calibre_plugins.koreader_collections.calibre_state import (
    build_calibre_state,
    create_collection_column,
    has_collection_column,
    initialize_collection_values,
)


class FakeDB:
    def __init__(self, books, has_column=True):
        self.books = books
        self.field_metadata = {"#koreader_collections": {}} if has_column else {}
        self.created_columns = []
        self.set_field_calls = []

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

    def create_custom_column(self, **kwargs):
        self.created_columns.append(kwargs)

    def set_field(
        self,
        column,
        values,
        allow_case_change,
    ):
        self.set_field_calls.append(
            {
                "column": column,
                "values": values,
                "allow_case_change": allow_case_change,
            }
        )


class TestCollectionColumn(unittest.TestCase):
    def test_has_collection_column(self):
        db = FakeDB({})

        self.assertTrue(
            has_collection_column(db),
        )

    def test_missing_collection_column(self):
        db = FakeDB(
            {},
            has_column=False,
        )

        self.assertFalse(
            has_collection_column(db),
        )

    def test_create_collection_column(self):
        db = FakeDB({})

        create_collection_column(
            db,
            "KOReader Collections",
        )

        self.assertEqual(
            db.created_columns,
            [
                {
                    "label": "koreader_collections",
                    "name": "KOReader Collections",
                    "datatype": "text",
                    "is_multiple": True,
                    "editable": True,
                    "display": {},
                }
            ],
        )

    def test_create_collection_column_with_custom_name(self):
        db = FakeDB({})

        create_collection_column(
            db,
            "Colecciones de KOReader",
        )

        self.assertEqual(
            db.created_columns,
            [
                {
                    "label": "koreader_collections",
                    "name": "Colecciones de KOReader",
                    "datatype": "text",
                    "is_multiple": True,
                    "editable": True,
                    "display": {},
                }
            ],
        )


class TestBuildCalibreState(unittest.TestCase):
    def test_empty_multiple_column(self):
        db = FakeDB(
            {
                1: {
                    "uuid": "uuid-1",
                    "collections": (),
                },
            }
        )

        collections, books = build_calibre_state(db)

        self.assertEqual(
            collections,
            {},
        )

        self.assertEqual(
            books[1]["collections"],
            set(),
        )

    def test_normalizes_collection_names(self):
        db = FakeDB(
            {
                1: {
                    "uuid": "uuid-1",
                    "collections": (
                        " Science ",
                        "",
                        "Books",
                    ),
                },
            }
        )

        collections, books = build_calibre_state(db)

        self.assertEqual(
            books[1]["collections"],
            {
                "Science",
                "Books",
            },
        )

        self.assertEqual(
            collections,
            {
                "Science": {1},
                "Books": {1},
            },
        )

    def test_missing_uuid_is_ignored(self):
        db = FakeDB(
            {
                1: {
                    "uuid": None,
                    "collections": ("Books",),
                },
            }
        )

        collections, books = build_calibre_state(db)

        self.assertEqual(
            collections,
            {},
        )

        self.assertEqual(
            books,
            {},
        )


class TestInitializeCollectionValues(unittest.TestCase):
    def test_maps_collection_lpath_to_calibre_book(self):
        db = FakeDB(
            {
                1: {
                    "uuid": "uuid-1",
                    "collections": (),
                },
            }
        )

        collections = {
            "Books": {
                "files": {
                    "/mnt/us/koreader/books/book-one.epub": {
                        "index": 1,
                        "order": 7,
                    },
                },
            },
        }

        calibre_books = {
            1: {
                "uuid": "uuid-1",
                "collections": set(),
            },
        }

        device_books = {
            "uuid-1": {
                "lpath": "/mnt/us/koreader/books/book-one.epub",
            },
        }

        result = initialize_collection_values(
            db,
            collections,
            calibre_books,
            device_books,
            set(),
        )

        self.assertEqual(
            result,
            {
                1: {"Books"},
            },
        )

        self.assertEqual(
            db.set_field_calls,
            [
                {
                    "column": "#koreader_collections",
                    "values": {
                        1: ("Books",),
                    },
                    "allow_case_change": False,
                }
            ],
        )

    def test_excluded_collection_is_not_initialized(self):
        db = FakeDB(
            {
                1: {
                    "uuid": "uuid-1",
                    "collections": (),
                },
            }
        )

        collections = {
            "Terror": {
                "files": {
                    "/mnt/us/koreader/books/book-one.epub": {
                        "index": 1,
                        "order": 1,
                    },
                },
            },
        }

        calibre_books = {
            1: {
                "uuid": "uuid-1",
                "collections": set(),
            },
        }

        device_books = {
            "uuid-1": {
                "lpath": "/mnt/us/koreader/books/book-one.epub",
            },
        }

        result = initialize_collection_values(
            db,
            collections,
            calibre_books,
            device_books,
            {"Terror"},
        )

        self.assertEqual(
            result,
            {},
        )

        self.assertEqual(
            db.set_field_calls,
            [],
        )

    def test_book_missing_from_calibre_is_ignored(self):
        db = FakeDB({})

        collections = {
            "Books": {
                "files": {
                    "/mnt/us/koreader/books/book-one.epub": {
                        "index": 1,
                        "order": 1,
                    },
                },
            },
        }

        result = initialize_collection_values(
            db,
            collections,
            {},
            {
                "uuid-1": {
                    "lpath": "/mnt/us/koreader/books/book-one.epub",
                },
            },
            set(),
        )

        self.assertEqual(result, {})

        self.assertEqual(
            db.set_field_calls,
            [],
        )

    def test_duplicate_device_filenames_keep_first_match(self):
        db = FakeDB(
            {
                1: {
                    "uuid": "uuid-1",
                    "collections": (),
                },
                2: {
                    "uuid": "uuid-2",
                    "collections": (),
                },
            }
        )

        collections = {
            "Books": {
                "files": {
                    "/mnt/us/koreader/books/same.epub": {
                        "index": 1,
                        "order": 1,
                    },
                },
            },
        }

        calibre_books = {
            1: {
                "uuid": "uuid-1",
                "collections": set(),
            },
            2: {
                "uuid": "uuid-2",
                "collections": set(),
            },
        }

        device_books = {
            "uuid-1": {
                "lpath": "same.epub",
            },
            "uuid-2": {
                "lpath": "same.epub",
            },
        }

        result = initialize_collection_values(
            db,
            collections,
            calibre_books,
            device_books,
            set(),
        )

        self.assertEqual(
            result,
            {
                1: {"Books"},
            },
        )


if __name__ == "__main__":
    unittest.main()
