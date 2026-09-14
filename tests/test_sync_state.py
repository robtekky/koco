import unittest

from calibre_plugins.koreader_collections.sync_state import (
    build_calibre_basenames_by_collection,
    build_collection_update_payload,
    build_sync_update,
    rebase_calibre_collections,
)


class TestBuildCalibreBasenamesByCollection(unittest.TestCase):
    def test_resolves_calibre_books_to_koreader_basenames(self):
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
                "lpath": "book-one.epub",
                "path": "/mnt/us/books/book-one.epub",
            },
        }

        result = build_calibre_basenames_by_collection(
            calibre_books,
            device_books,
        )

        self.assertEqual(
            result,
            {
                "Books": {
                    "book-one.epub",
                },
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
                "path": "/mnt/us/koreader/books/book-one.epub",
            },
        }

        result = build_calibre_basenames_by_collection(
            calibre_books,
            device_books,
        )

        self.assertEqual(
            result,
            {
                "Books": {
                    "book-one.epub",
                },
                "Science": {
                    "book-one.epub",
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

        result = build_calibre_basenames_by_collection(
            calibre_books,
            {},
        )

        self.assertEqual(
            result,
            {},
        )

    def test_ignores_books_without_collections(self):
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

        result = build_calibre_basenames_by_collection(
            calibre_books,
            device_books,
        )

        self.assertEqual(
            result,
            {},
        )


class TestRebaseCalibreCollections(unittest.TestCase):
    def test_rebases_pending_membership_changes_onto_new_base(self):
        result = rebase_calibre_collections(
            previous_base={
                "Books": {1, 2},
            },
            current_desired={
                "Books": {1, 3},
            },
            new_base={
                "Books": {1, 2, 4},
            },
            excluded_collections=set(),
        )

        self.assertEqual(
            result,
            {
                "Books": {1, 3, 4},
            },
        )

    def test_preserves_new_koreader_memberships(self):
        result = rebase_calibre_collections(
            previous_base={
                "Books": {1, 2},
            },
            current_desired={
                "Books": {1, 2, 3},
            },
            new_base={
                "Books": {1, 2, 4},
            },
            excluded_collections=set(),
        )

        self.assertEqual(
            result,
            {
                "Books": {1, 2, 3, 4},
            },
        )

    def test_reapplies_pending_removal_to_new_base(self):
        result = rebase_calibre_collections(
            previous_base={
                "Books": {1, 2, 3},
            },
            current_desired={
                "Books": {1, 3},
            },
            new_base={
                "Books": {1, 2, 3, 4},
            },
            excluded_collections=set(),
        )

        self.assertEqual(
            result,
            {
                "Books": {1, 3, 4},
            },
        )

    def test_preserves_new_calibre_collection(self):
        result = rebase_calibre_collections(
            previous_base={
                "Books": {1},
            },
            current_desired={
                "Books": {1},
                "New": {2},
            },
            new_base={
                "Books": {1, 3},
            },
            excluded_collections=set(),
        )

        self.assertEqual(
            result,
            {
                "Books": {1, 3},
                "New": {2},
            },
        )

    def test_calibre_created_collection_uses_current_desired_when_also_in_new_base(
        self,
    ):
        result = rebase_calibre_collections(
            previous_base={
                "Books": {1},
            },
            current_desired={
                "Books": {1},
                "New": {2, 3},
            },
            new_base={
                "Books": {1, 4},
                "New": {5, 6},
            },
            excluded_collections=set(),
        )

        self.assertEqual(
            result,
            {
                "Books": {1, 4},
                "New": {2, 3},
            },
        )

    def test_excluded_new_calibre_collection_is_not_added(self):
        result = rebase_calibre_collections(
            previous_base={
                "Books": {1},
            },
            current_desired={
                "Books": {1},
                "Excluded": {2, 3},
            },
            new_base={
                "Books": {1, 4},
            },
            excluded_collections={"Excluded"},
        )

        self.assertEqual(
            result,
            {
                "Books": {1, 4},
            },
        )

    def test_preserves_new_empty_calibre_collection(self):
        result = rebase_calibre_collections(
            previous_base={
                "Books": {1},
            },
            current_desired={
                "Books": {1},
                "Empty": set(),
            },
            new_base={
                "Books": {1, 3},
            },
            excluded_collections=set(),
        )

        self.assertEqual(
            result,
            {
                "Books": {1, 3},
                "Empty": set(),
            },
        )

    def test_removes_calibre_removed_collection_from_new_base(self):
        result = rebase_calibre_collections(
            previous_base={
                "Books": {1},
                "Old": {2},
            },
            current_desired={
                "Books": {1},
            },
            new_base={
                "Books": {1, 3},
                "Old": {2, 4},
                "NewOnKindle": {5},
            },
            excluded_collections=set(),
        )

        self.assertEqual(
            result,
            {
                "Books": {1, 3},
                "NewOnKindle": {5},
            },
        )

    def test_preserves_empty_koreader_collection(self):
        result = rebase_calibre_collections(
            previous_base={
                "Books": {1},
                "Empty": set(),
            },
            current_desired={
                "Books": {1},
                "Empty": set(),
            },
            new_base={
                "Books": {1, 2},
                "Empty": set(),
                "NewOnKindle": set(),
            },
            excluded_collections=set(),
        )

        self.assertEqual(
            result,
            {
                "Books": {1, 2},
                "Empty": set(),
                "NewOnKindle": set(),
            },
        )

    def test_excluded_collection_is_taken_from_new_base_unchanged(self):
        result = rebase_calibre_collections(
            previous_base={
                "Books": {1},
                "Excluded": {2},
            },
            current_desired={
                "Books": {1, 3},
                "Excluded": {99},
            },
            new_base={
                "Books": {1, 2},
                "Excluded": {4, 5},
            },
            excluded_collections={"Excluded"},
        )

        self.assertEqual(
            result,
            {
                "Books": {1, 2, 3},
                "Excluded": {4, 5},
            },
        )

    def test_excluded_new_koreader_collection_is_preserved(self):
        result = rebase_calibre_collections(
            previous_base={
                "Books": {1},
            },
            current_desired={
                "Books": {1},
            },
            new_base={
                "Books": {1},
                "Excluded": {2},
            },
            excluded_collections={"Excluded"},
        )

        self.assertEqual(
            result,
            {
                "Books": {1},
                "Excluded": {2},
            },
        )


class TestBuildSyncUpdate(unittest.TestCase):
    def test_adds_missing_collection_and_memberships(self):
        calibre_collections = {
            "Books": {1},
        }

        calibre_books = {
            1: {
                "uuid": "uuid-1",
                "collections": {"Books"},
            },
        }

        device_books = {
            "uuid-1": {
                "lpath": "book.epub",
                "path": "/mnt/us/books/book.epub",
            },
        }

        result = build_sync_update(
            calibre_collections,
            calibre_books,
            device_books,
            {},
            set(),
        )

        self.assertEqual(
            result,
            {
                "add": {
                    "Books": {
                        "book.epub",
                    },
                },
                "add_collections": {"Books"},
            },
        )

    def test_adds_empty_calibre_collection(self):
        calibre_collections = {
            "Empty": set(),
        }

        result = build_sync_update(
            calibre_collections,
            {},
            {},
            {},
            set(),
        )

        self.assertEqual(
            result,
            {
                "add_collections": {"Empty"},
            },
        )

    def test_removes_koreader_only_collection(self):
        result = build_sync_update(
            {},
            {},
            {
                "uuid-old": {
                    "lpath": "old.epub",
                    "path": "/mnt/us/books/old.epub",
                    "book": object(),
                },
            },
            {
                "Old": {
                    "old.epub",
                },
            },
            set(),
        )

        self.assertEqual(
            result,
            {
                "remove_collections": {"Old"},
            },
        )

    def test_preserves_unmanaged_membership_in_existing_collection(self):
        unmanaged_basename = "unmanaged.epub"

        result = build_sync_update(
            {
                "Books": set(),
            },
            {},
            {},
            {
                "Books": {
                    unmanaged_basename,
                },
            },
            set(),
        )

        self.assertEqual(result, {})

    def test_preserves_collection_with_unmanaged_book(self):
        unmanaged_basename = "unmanaged.epub"

        result = build_sync_update(
            {},
            {},
            {},
            {
                "Books": {
                    unmanaged_basename,
                },
            },
            set(),
        )

        self.assertEqual(result, {})

    def test_removes_koreader_only_empty_collection(self):
        result = build_sync_update(
            {},
            {},
            {},
            {
                "Old": set(),
            },
            set(),
        )

        self.assertEqual(
            result,
            {
                "remove_collections": {"Old"},
            },
        )

    def test_updates_memberships_of_existing_collection(self):
        calibre_collections = {
            "Books": {1},
        }

        calibre_books = {
            1: {
                "uuid": "uuid-1",
                "collections": {"Books"},
            },
        }

        device_books = {
            "uuid-1": {
                "lpath": "new.epub",
                "path": "/mnt/us/books/new.epub",
            },
            "uuid-old": {
                "lpath": "old.epub",
                "path": "/mnt/us/koreader/books/old.epub",
            },
        }

        result = build_sync_update(
            calibre_collections,
            calibre_books,
            device_books,
            {
                "Books": {
                    "old.epub",
                },
            },
            set(),
        )

        self.assertEqual(
            result,
            {
                "add": {
                    "Books": {
                        "new.epub",
                    },
                },
                "remove": {
                    "Books": {
                        "old.epub",
                    },
                },
            },
        )

    def test_removes_only_managed_members_from_mixed_collection(self):
        result = build_sync_update(
            {},
            {},
            {
                "uuid-managed": {
                    "lpath": "managed.epub",
                    "path": "/mnt/us/books/managed.epub",
                },
            },
            {
                "Books": {
                    "managed.epub",
                    "unmanaged.epub",
                },
            },
            set(),
        )

        self.assertEqual(
            result,
            {
                "remove": {
                    "Books": {
                        "managed.epub",
                    },
                },
            },
        )

    def test_excluded_collection_is_untouched(self):
        result = build_sync_update(
            {
                "Excluded": {1},
            },
            {
                1: {
                    "uuid": "uuid-1",
                    "collections": {"Excluded"},
                },
            },
            {
                "uuid-1": {
                    "lpath": "book.epub",
                    "path": "/mnt/us/books/book.epub",
                },
            },
            {
                "Excluded": {
                    "other.epub",
                },
            },
            {"Excluded"},
        )

        self.assertEqual(result, {})

    def test_does_not_generate_false_membership_diff_for_same_book_basename(
        self,
    ):
        calibre_collections = {
            "Books": {1},
        }

        calibre_books = {
            1: {
                "uuid": "uuid-1",
                "collections": {"Books"},
            },
        }

        device_books = {
            "uuid-1": {
                "lpath": "book.epub",
                "path": "/mnt/us/koreader/books/book.epub",
            },
        }

        result = build_sync_update(
            calibre_collections,
            calibre_books,
            device_books,
            {
                "Books": {
                    "book.epub",
                },
            },
            set(),
        )

        self.assertEqual(
            result,
            {},
        )

    def test_adds_existing_book_using_basename(self):
        result = build_sync_update(
            {
                "Books": {1},
            },
            {
                1: {
                    "uuid": "uuid-1",
                    "collections": {"Books"},
                },
            },
            {
                "uuid-1": {
                    "lpath": "book.epub",
                    "path": "/mnt/us/books/book.epub",
                },
            },
            {
                "Other": {
                    "book.epub",
                },
                "Books": set(),
            },
            set(),
        )

        self.assertEqual(
            result,
            {
                "add": {
                    "Books": {
                        "book.epub",
                    },
                },
                "remove_collections": {"Other"},
            },
        )

    def test_adds_uncollected_book_using_basename(self):
        result = build_sync_update(
            {
                "Books": {1},
            },
            {
                1: {
                    "uuid": "uuid-1",
                    "collections": {"Books"},
                },
            },
            {
                "uuid-1": {
                    "lpath": "book.epub",
                    "path": "/mnt/us/koreader/books/book.epub",
                },
            },
            {},
            set(),
        )

        self.assertEqual(
            result,
            {
                "add": {
                    "Books": {
                        "book.epub",
                    },
                },
                "add_collections": {"Books"},
            },
        )


class TestBuildCollectionUpdatePayload(unittest.TestCase):
    def test_converts_sets_to_json_native_lists(self):
        update = {
            "add": {
                "Books": {
                    "book-two.epub",
                    "book-one.epub",
                },
            },
            "remove": {
                "Books": {
                    "old.epub",
                },
            },
            "add_collections": {
                "Empty",
                "Books",
            },
            "remove_collections": {
                "Old",
            },
        }

        result = build_collection_update_payload(update)

        self.assertEqual(
            result,
            {
                "add": {
                    "Books": [
                        "book-one.epub",
                        "book-two.epub",
                    ],
                },
                "remove": {
                    "Books": [
                        "old.epub",
                    ],
                },
                "add_collections": [
                    "Books",
                    "Empty",
                ],
                "remove_collections": [
                    "Old",
                ],
            },
        )

    def test_preserves_empty_update(self):
        result = build_collection_update_payload({})

        self.assertEqual(
            result,
            {},
        )


if __name__ == "__main__":
    unittest.main()
