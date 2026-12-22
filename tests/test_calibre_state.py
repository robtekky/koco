import unittest
from types import SimpleNamespace

from calibre_plugins.koreader_collections.calibre_state import (
    COLLECTION_COLUMN_KEY,
    build_calibre_collections_from_koreader,
    build_calibre_state,
    create_collection_column,
    get_empty_collections,
    has_collection_column,
    is_collection_column_owned,
    set_empty_collections,
)


class FakeDB:
    def __init__(self, books, has_column=True, formats=None):
        self.books = books
        self.formats = formats or {}
        self.field_metadata = {COLLECTION_COLUMN_KEY: {}} if has_column else {}
        self.created_columns = []
        self.set_field_calls = []
        self.prefs = {}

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

    def format_files(self, book_id):
        return self.formats.get(book_id, {})

    def create_custom_column(self, **kwargs):
        self.created_columns.append(kwargs)

    def pref(self, key):
        return self.prefs.get(key)

    def set_pref(self, key, value):
        self.prefs[key] = value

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

        self.assertEqual(
            db.pref("koreader_collections_column"),
            "KOReader Collections",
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

        self.assertEqual(
            db.pref("koreader_collections_column"),
            "Colecciones de KOReader",
        )

    def test_collection_column_is_owned_when_marked(self):
        db = FakeDB({})

        db.set_pref(
            "koreader_collections_column",
            "KOReader Collections",
        )

        self.assertTrue(
            is_collection_column_owned(
                db,
                "KOReader Collections",
            ),
        )

    def test_collection_column_is_not_owned_when_unmarked(self):
        db = FakeDB({})

        self.assertFalse(
            is_collection_column_owned(
                db,
                "KOReader Collections",
            ),
        )

    def test_empty_collections_default_to_empty_set(self):
        db = FakeDB({})

        self.assertEqual(
            get_empty_collections(db),
            set(),
        )

    def test_set_and_get_empty_collections(self):
        db = FakeDB({})

        set_empty_collections(
            db,
            {
                "Historia",
                "Fantasía",
            },
        )

        self.assertEqual(
            get_empty_collections(db),
            {
                "Historia",
                "Fantasía",
            },
        )

    def test_set_empty_collections_strips_and_discards_blank_names(self):
        db = FakeDB({})

        set_empty_collections(
            db,
            {
                " Historia ",
                "  ",
                "",
                "Fantasía",
            },
        )

        self.assertEqual(
            get_empty_collections(db),
            {
                "Historia",
                "Fantasía",
            },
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

    def test_missing_collection_column_uses_empty_value(self):
        db = FakeDB(
            {
                1: {
                    "uuid": "uuid-1",
                },
            },
            has_column=False,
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

    def test_none_collection_value_uses_empty_value(self):
        db = FakeDB(
            {
                1: {
                    "uuid": "uuid-1",
                    "collections": None,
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

    def test_scalar_collection_value_is_normalized_to_tuple(self):
        db = FakeDB(
            {
                1: {
                    "uuid": "uuid-1",
                    "collections": " Science ",
                },
            }
        )

        collections, books = build_calibre_state(db)

        self.assertEqual(
            collections,
            {
                "Science": {1},
            },
        )

        self.assertEqual(
            books[1]["collections"],
            {"Science"},
        )

    def test_preserves_explicit_empty_collections(self):
        db = FakeDB(
            {
                1: {
                    "uuid": "uuid-1",
                    "collections": (),
                },
            }
        )

        set_empty_collections(
            db,
            {
                "Empty Collection",
            },
        )

        collections, books = build_calibre_state(db)

        self.assertEqual(
            collections,
            {
                "Empty Collection": set(),
            },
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

    def test_uses_batch_all_field_for_when_available(self):
        db = FakeDB(
            {
                1: {
                    "uuid": "uuid-1",
                    "collections": ("Fantasía", "Historia"),
                },
            }
        )
        db.all_field_for = lambda field, _ids: {
            1: "uuid-1" if field == "uuid" else ("Fantasía", "Historia")
        }

        collections, books = build_calibre_state(db)

        self.assertEqual(
            collections,
            {
                "Fantasía": {1},
                "Historia": {1},
            },
        )
        self.assertEqual(books[1]["uuid"], "uuid-1")


class TestBuildCalibreCollectionsFromKoreader(unittest.TestCase):
    def test_resolves_koreader_memberships_to_calibre_book_ids(self):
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

        result = build_calibre_collections_from_koreader(
            {
                "Books": {
                    "/mnt/us/books/one - Author (1).epub",
                    "/mnt/us/books/two - Author (2).epub",
                },
            },
            calibre_books,
        )

        self.assertEqual(
            result,
            {
                "Books": {1, 2},
            },
        )

    def test_preserves_empty_koreader_collection(self):
        result = build_calibre_collections_from_koreader(
            {
                "Empty": set(),
            },
            {},
        )

        self.assertEqual(
            result,
            {
                "Empty": set(),
            },
        )

    def test_preserves_collection_when_no_books_resolve(self):
        result = build_calibre_collections_from_koreader(
            {
                "Books": {
                    "/mnt/us/books/unknown - Author (999).epub",
                },
            },
            {},
        )

        self.assertEqual(
            result,
            {
                "Books": set(),
            },
        )

    def test_ignores_koreader_memberships_without_calibre_book(self):
        calibre_books = {
            1: {
                "uuid": "uuid-1",
                "collections": set(),
            },
        }

        result = build_calibre_collections_from_koreader(
            {
                "Books": {
                    "/mnt/us/books/known - Author (1).epub",
                    "/mnt/us/books/unknown - Author (999).epub",
                },
            },
            calibre_books,
        )

        self.assertEqual(
            result,
            {
                "Books": {1},
            },
        )

    def test_excluded_collection_keeps_memberships(self):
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

        result = build_calibre_collections_from_koreader(
            {
                "Books": {
                    "/mnt/us/books/one - Author (1).epub",
                },
                "Excluded": {
                    "/mnt/us/books/two - Author (2).epub",
                },
            },
            calibre_books,
        )

        self.assertEqual(
            result,
            {
                "Books": {1},
                "Excluded": {2},
            },
        )

    def test_book_can_belong_to_multiple_collections(self):
        calibre_books = {
            1: {
                "uuid": "uuid-1",
                "collections": set(),
            },
        }

        result = build_calibre_collections_from_koreader(
            {
                "Books": {
                    "/mnt/us/books/one - Author (1).epub",
                },
                "Science": {
                    "/mnt/us/books/one - Author (1).epub",
                },
            },
            calibre_books,
        )

        self.assertEqual(
            result,
            {
                "Books": {1},
                "Science": {1},
            },
        )

    def test_same_book_id_resolves_regardless_of_filename(self):
        calibre_books = {
            45: {
                "uuid": "uuid-45",
                "collections": set(),
            },
        }

        result = build_calibre_collections_from_koreader(
            {
                "Fiction": {
                    "/some/path/Al faro - Virginia Woolf (45).epub",
                },
            },
            calibre_books,
        )

        self.assertEqual(
            result,
            {
                "Fiction": {45},
            },
        )

    def test_full_device_path_is_irrelevant_to_resolution(self):
        calibre_books = {
            45: {
                "uuid": "uuid-45",
                "collections": set(),
            },
        }

        result = build_calibre_collections_from_koreader(
            {
                "Fiction": {
                    (
                        "/home/roberto/Projects/myprojects/lua/koreader-dev/"
                        "books/Al faro - Virginia Woolf (45).epub"
                    ),
                },
            },
            calibre_books,
        )

        self.assertEqual(
            result,
            {
                "Fiction": {45},
            },
        )

    def test_ignores_filename_without_book_id(self):
        calibre_books = {
            1: {
                "uuid": "uuid-1",
                "collections": set(),
            },
        }

        result = build_calibre_collections_from_koreader(
            {
                "Books": {
                    (
                        "/mnt/us/books/!Aja! Paradojas que te hacen pensar "
                        "- Martin Gardner.epub"
                    ),
                },
            },
            calibre_books,
        )

        self.assertEqual(
            result,
            {
                "Books": set(),
            },
        )

    def test_ignores_nonexistent_book_id(self):
        calibre_books = {
            1: {
                "uuid": "uuid-1",
                "collections": set(),
            },
        }

        result = build_calibre_collections_from_koreader(
            {
                "Books": {
                    "/mnt/us/books/unknown - Author (999).epub",
                },
            },
            calibre_books,
        )

        self.assertEqual(
            result,
            {
                "Books": set(),
            },
        )


if __name__ == "__main__":
    unittest.main()
