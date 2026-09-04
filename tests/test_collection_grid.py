import unittest

from calibre_plugins.koreader_collections.collection_grid import (
    CollectionGridState,
    GridBook,
    book_search_score,
    collection_search_score,
    filter_books,
    filter_collections,
    fuzzy_score,
    page_count,
    page_items,
)


class TestFuzzyScore(unittest.TestCase):
    def test_empty_query_matches_everything(self):
        self.assertEqual(
            fuzzy_score("", "Fantasía"),
            1.0,
        )

    def test_exact_match_has_highest_score(self):
        self.assertEqual(
            fuzzy_score("Fantasía", "Fantasía"),
            1.0,
        )

    def test_matching_is_case_and_accent_insensitive(self):
        self.assertEqual(
            fuzzy_score("fantasia", "Fantasía"),
            1.0,
        )

    def test_prefix_scores_above_substring(self):
        self.assertGreater(
            fuzzy_score("fant", "Fantasía"),
            fuzzy_score("asia", "Fantasía"),
        )

    def test_fuzzy_match_can_find_close_typo(self):
        score = fuzzy_score(
            "fantasi",
            "Fantasía",
        )

        self.assertGreaterEqual(
            score,
            0.45,
        )


class TestBookSearch(unittest.TestCase):
    def setUp(self):
        self.books = [
            GridBook(
                book_id=1,
                title="El Hobbit",
                authors="J. R. R. Tolkien",
                collections=frozenset({"Fantasía"}),
            ),
            GridBook(
                book_id=2,
                title="El Señor de los Anillos",
                authors="J. R. R. Tolkien",
                collections=frozenset({"Fantasía"}),
            ),
            GridBook(
                book_id=3,
                title="Fundación",
                authors="Isaac Asimov",
                collections=frozenset({"Ciencia ficción"}),
            ),
        ]

    def test_empty_query_returns_all_books_sorted(self):
        result = filter_books(
            self.books,
            "",
        )

        self.assertEqual(
            [book.book_id for book in result],
            [1, 2, 3],
        )

    def test_title_match_is_preferred(self):
        score = book_search_score(
            "hobbit",
            self.books[0],
        )

        self.assertGreater(
            score,
            book_search_score(
                "tolkien",
                self.books[0],
            ),
        )

    def test_author_search_finds_books(self):
        result = filter_books(
            self.books,
            "tolkien",
        )

        self.assertEqual(
            [book.book_id for book in result],
            [1, 2],
        )

    def test_title_search_finds_books(self):
        result = filter_books(
            self.books,
            "hobbit",
        )

        self.assertEqual(
            [book.book_id for book in result],
            [1],
        )

    def test_fuzzy_title_search_finds_book(self):
        result = filter_books(
            self.books,
            "hobbti",
        )

        self.assertEqual(
            [book.book_id for book in result],
            [1],
        )

    def test_unrelated_query_returns_no_books(self):
        result = filter_books(
            self.books,
            "quantum mechanics",
        )

        self.assertEqual(
            result,
            [],
        )


class TestCollectionSearch(unittest.TestCase):
    def setUp(self):
        self.collections = [
            "Fantasía",
            "Historia",
            "Terror",
            "Ciencia ficción",
        ]

    def test_empty_query_sorts_collections(self):
        result = filter_collections(
            self.collections,
            "",
        )

        self.assertEqual(
            result,
            [
                "Ciencia ficción",
                "Fantasía",
                "Historia",
                "Terror",
            ],
        )

    def test_exact_collection_match_is_ranked_first(self):
        result = filter_collections(
            self.collections,
            "Historia",
        )

        self.assertEqual(
            result[0],
            "Historia",
        )

    def test_fuzzy_collection_search_finds_target(self):
        result = filter_collections(
            self.collections,
            "fantasi",
        )

        self.assertEqual(
            result[0],
            "Fantasía",
        )

    def test_collection_search_score_prefers_exact_match(self):
        self.assertEqual(
            collection_search_score(
                "Terror",
                "Terror",
            ),
            1.0,
        )


class TestCollectionGridState(unittest.TestCase):
    def setUp(self):
        self.books = [
            GridBook(
                book_id=1,
                title="El Hobbit",
                authors="J. R. R. Tolkien",
                collections=frozenset({"Fantasía"}),
            ),
            GridBook(
                book_id=2,
                title="Fundación",
                authors="Isaac Asimov",
                collections=frozenset(),
            ),
        ]

        self.state = CollectionGridState(
            self.books,
            {
                "Fantasía",
                "Historia",
            },
            set(),
        )

    def test_initial_state_preserves_books_and_collections(self):
        self.assertEqual(
            {book.book_id for book in self.state.books},
            {1, 2},
        )

        self.assertEqual(
            self.state.collections,
            {
                "Fantasía",
                "Historia",
            },
        )

        self.assertEqual(
            self.state.new_collections,
            set(),
        )

        self.assertEqual(
            self.state.removed_collections,
            set(),
        )

        self.assertFalse(
            self.state.has_pending_changes(),
        )

    def test_add_collection_trims_name(self):
        result = self.state.add_collection(
            "  Ciencia ficción  ",
        )

        self.assertEqual(
            result,
            "Ciencia ficción",
        )

        self.assertIn(
            "Ciencia ficción",
            self.state.collections,
        )

        self.assertIn(
            "Ciencia ficción",
            self.state.new_collections,
        )

        self.assertTrue(
            self.state.has_pending_changes(),
        )

    def test_add_collection_rejects_empty_name(self):
        with self.assertRaises(ValueError):
            self.state.add_collection("   ")

    def test_add_collection_rejects_duplicate_case_insensitively(self):
        with self.assertRaises(ValueError):
            self.state.add_collection(
                "fantasía",
            )

    def test_new_collection_can_be_empty_in_grid(self):
        self.state.add_collection(
            "Ciencia ficción",
        )

        self.assertIn(
            "Ciencia ficción",
            self.state.collections,
        )

        self.assertIn(
            "Ciencia ficción",
            self.state.new_collections,
        )

        self.assertTrue(
            self.state.has_pending_changes(),
        )

        self.assertEqual(
            self.state.pending_change_count(),
            1,
        )

    def test_new_collection_with_book_is_retained(self):
        self.state.add_collection(
            "Ciencia ficción",
        )

        self.state.set_membership(
            2,
            "Ciencia ficción",
            True,
        )

        self.assertIn(
            "Ciencia ficción",
            self.state.collections,
        )

        self.assertIn(
            "Ciencia ficción",
            self.state.new_collections,
        )

        self.assertTrue(
            self.state.is_member(
                2,
                "Ciencia ficción",
            ),
        )

        self.assertTrue(
            self.state.has_pending_changes(),
        )

        self.assertEqual(
            self.state.pending_change_count(),
            2,
        )

    def test_removing_new_collection_cancels_creation(self):
        self.state.add_collection(
            "Ciencia ficción",
        )

        self.state.set_membership(
            2,
            "Ciencia ficción",
            True,
        )

        self.state.remove_collection(
            "Ciencia ficción",
        )

        self.assertNotIn(
            "Ciencia ficción",
            self.state.collections,
        )

        self.assertNotIn(
            "Ciencia ficción",
            self.state.new_collections,
        )

        self.assertNotIn(
            "Ciencia ficción",
            self.state.removed_collections,
        )

        self.assertFalse(
            self.state.is_member(
                2,
                "Ciencia ficción",
            ),
        )

        self.assertFalse(
            self.state.has_pending_changes(),
        )

        self.assertEqual(
            self.state.pending_memberships(),
            {},
        )

    def test_removing_existing_collection_marks_it_as_removed(self):
        self.state.remove_collection(
            "Historia",
        )

        self.assertNotIn(
            "Historia",
            self.state.collections,
        )

        self.assertIn(
            "Historia",
            self.state.removed_collections,
        )

        self.assertTrue(
            self.state.has_pending_changes(),
        )

        self.assertEqual(
            self.state.pending_change_count(),
            1,
        )

    def test_excluded_collection_cannot_be_removed(self):
        state = CollectionGridState(
            self.books,
            {
                "Fantasía",
                "Historia",
            },
            {"Fantasía"},
        )

        original_collections = set(state.collections)

        with self.assertRaises(ValueError):
            state.remove_collection(
                "Fantasía",
            )

        self.assertEqual(
            state.collections,
            original_collections,
        )

        self.assertNotIn(
            "Fantasía",
            state.removed_collections,
        )

        self.assertFalse(
            state.has_pending_changes(),
        )

    def test_excluded_collection_membership_cannot_be_modified(self):
        state = CollectionGridState(
            self.books,
            {
                "Fantasía",
                "Historia",
            },
            {"Fantasía"},
        )

        original_memberships = state.current_memberships()

        with self.assertRaises(ValueError):
            state.set_membership(
                1,
                "Fantasía",
                False,
            )

        self.assertEqual(
            state.current_memberships(),
            original_memberships,
        )

        self.assertFalse(
            state.has_pending_changes(),
        )

    def test_removing_existing_collection_removes_book_memberships(self):
        self.state.set_membership(
            1,
            "Historia",
            True,
        )

        self.assertTrue(
            self.state.is_member(
                1,
                "Historia",
            ),
        )

        self.state.remove_collection(
            "Historia",
        )

        self.assertFalse(
            self.state.is_member(
                1,
                "Historia",
            ),
        )

        self.assertNotIn(
            "Historia",
            self.state.collections,
        )

        self.assertIn(
            "Historia",
            self.state.removed_collections,
        )

    def test_readding_removed_collection_cancels_removal(self):
        self.state.remove_collection(
            "Historia",
        )

        self.assertIn(
            "Historia",
            self.state.removed_collections,
        )

        self.state.add_collection(
            "Historia",
        )

        self.assertIn(
            "Historia",
            self.state.collections,
        )

        self.assertNotIn(
            "Historia",
            self.state.new_collections,
        )

        self.assertNotIn(
            "Historia",
            self.state.removed_collections,
        )

        self.assertFalse(
            self.state.has_pending_changes(),
        )

    def test_membership_can_be_added(self):
        self.state.set_membership(
            2,
            "Historia",
            True,
        )

        self.assertTrue(
            self.state.is_member(
                2,
                "Historia",
            ),
        )

        self.assertEqual(
            self.state.changed_books(),
            {2},
        )

        self.assertEqual(
            self.state.pending_change_count(),
            1,
        )

    def test_membership_can_be_removed(self):
        self.state.set_membership(
            1,
            "Fantasía",
            False,
        )

        self.assertFalse(
            self.state.is_member(
                1,
                "Fantasía",
            ),
        )

        self.assertEqual(
            self.state.changed_books(),
            {1},
        )

        self.assertEqual(
            self.state.pending_change_count(),
            1,
        )

    def test_toggle_membership_returns_new_state(self):
        self.assertFalse(
            self.state.is_member(
                2,
                "Historia",
            ),
        )

        new_value = self.state.toggle_membership(
            2,
            "Historia",
        )

        self.assertTrue(
            new_value,
        )

        self.assertTrue(
            self.state.is_member(
                2,
                "Historia",
            ),
        )

    def test_toggle_membership_back_to_original_clears_pending_change(self):
        self.state.toggle_membership(
            2,
            "Historia",
        )

        self.state.toggle_membership(
            2,
            "Historia",
        )

        self.assertFalse(
            self.state.has_pending_changes(),
        )

        self.assertEqual(
            self.state.changed_books(),
            set(),
        )

    def test_pending_memberships_contains_current_state(self):
        self.state.set_membership(
            1,
            "Historia",
            True,
        )

        self.state.set_membership(
            1,
            "Fantasía",
            False,
        )

        self.assertEqual(
            self.state.pending_memberships(),
            {
                1: {"Historia"},
            },
        )

    def test_build_calibre_values_returns_sorted_tuples(self):
        self.state.set_membership(
            1,
            "Historia",
            True,
        )

        self.state.set_membership(
            1,
            "Fantasía",
            False,
        )

        self.assertEqual(
            self.state.build_calibre_values(),
            {
                1: ("Historia",),
            },
        )

    def test_cancel_discards_membership_changes(self):
        self.state.set_membership(
            2,
            "Historia",
            True,
        )

        self.assertTrue(
            self.state.has_pending_changes(),
        )

        self.state.cancel_changes()

        self.assertFalse(
            self.state.has_pending_changes(),
        )

        self.assertFalse(
            self.state.is_member(
                2,
                "Historia",
            ),
        )

    def test_cancel_restores_new_collection(self):
        self.state.add_collection(
            "Ciencia ficción",
        )

        self.assertIn(
            "Ciencia ficción",
            self.state.collections,
        )

        self.state.cancel_changes()

        self.assertNotIn(
            "Ciencia ficción",
            self.state.collections,
        )

        self.assertEqual(
            self.state.new_collections,
            set(),
        )

        self.assertEqual(
            self.state.removed_collections,
            set(),
        )

        self.assertFalse(
            self.state.has_pending_changes(),
        )

    def test_cancel_restores_removed_collection(self):
        self.state.remove_collection(
            "Historia",
        )

        self.assertNotIn(
            "Historia",
            self.state.collections,
        )

        self.assertIn(
            "Historia",
            self.state.removed_collections,
        )

        self.state.cancel_changes()

        self.assertIn(
            "Historia",
            self.state.collections,
        )

        self.assertEqual(
            self.state.removed_collections,
            set(),
        )

        self.assertFalse(
            self.state.has_pending_changes(),
        )

    def test_cancel_restores_collections_and_memberships(self):
        self.state.add_collection(
            "Ciencia ficción",
        )

        self.state.set_membership(
            2,
            "Ciencia ficción",
            True,
        )

        self.state.remove_collection(
            "Historia",
        )

        self.state.set_membership(
            1,
            "Fantasía",
            False,
        )

        self.state.cancel_changes()

        self.assertEqual(
            self.state.collections,
            {
                "Fantasía",
                "Historia",
            },
        )

        self.assertEqual(
            self.state.new_collections,
            set(),
        )

        self.assertEqual(
            self.state.removed_collections,
            set(),
        )

        self.assertTrue(
            self.state.is_member(
                1,
                "Fantasía",
            ),
        )

        self.assertFalse(
            self.state.is_member(
                2,
                "Historia",
            ),
        )

        self.assertFalse(
            self.state.has_pending_changes(),
        )

    def test_commit_accepts_current_memberships_as_new_baseline(self):
        self.state.set_membership(
            2,
            "Historia",
            True,
        )

        self.assertTrue(
            self.state.has_pending_changes(),
        )

        self.state.commit()

        self.assertFalse(
            self.state.has_pending_changes(),
        )

        self.assertEqual(
            self.state.pending_memberships(),
            {},
        )

        self.assertTrue(
            self.state.is_member(
                2,
                "Historia",
            ),
        )

    def test_commit_accepts_new_empty_collection(self):
        self.state.add_collection(
            "Ciencia ficción",
        )

        self.assertTrue(
            self.state.has_pending_changes(),
        )

        self.state.commit()

        self.assertFalse(
            self.state.has_pending_changes(),
        )

        self.assertEqual(
            self.state.new_collections,
            set(),
        )

        self.assertEqual(
            self.state.removed_collections,
            set(),
        )

        self.assertIn(
            "Ciencia ficción",
            self.state.collections,
        )

    def test_commit_accepts_new_collection_with_membership(self):
        self.state.add_collection(
            "Ciencia ficción",
        )

        self.state.set_membership(
            2,
            "Ciencia ficción",
            True,
        )

        self.state.commit()

        self.assertFalse(
            self.state.has_pending_changes(),
        )

        self.assertEqual(
            self.state.new_collections,
            set(),
        )

        self.assertIn(
            "Ciencia ficción",
            self.state.collections,
        )

        self.assertTrue(
            self.state.is_member(
                2,
                "Ciencia ficción",
            ),
        )

    def test_commit_accepts_removed_collection(self):
        self.state.remove_collection(
            "Historia",
        )

        self.state.commit()

        self.assertFalse(
            self.state.has_pending_changes(),
        )

        self.assertEqual(
            self.state.removed_collections,
            set(),
        )

        self.assertNotIn(
            "Historia",
            self.state.collections,
        )

    def test_unknown_book_raises_error(self):
        with self.assertRaises(KeyError):
            self.state.is_member(
                999,
                "Fantasía",
            )

    def test_unknown_collection_raises_error(self):
        with self.assertRaises(KeyError):
            self.state.set_membership(
                1,
                "Unknown",
                True,
            )

    def test_remove_unknown_collection_raises_error(self):
        with self.assertRaises(KeyError):
            self.state.remove_collection(
                "Unknown",
            )


class TestPagination(unittest.TestCase):
    def test_page_items_returns_requested_page(self):
        items = list(range(10))

        self.assertEqual(
            page_items(
                items,
                page=0,
                page_size=3,
            ),
            [0, 1, 2],
        )

        self.assertEqual(
            page_items(
                items,
                page=1,
                page_size=3,
            ),
            [3, 4, 5],
        )

        self.assertEqual(
            page_items(
                items,
                page=3,
                page_size=3,
            ),
            [9],
        )

    def test_page_items_out_of_range_returns_empty_list(self):
        self.assertEqual(
            page_items(
                [1, 2, 3],
                page=5,
                page_size=2,
            ),
            [],
        )

    def test_page_items_rejects_negative_page(self):
        with self.assertRaises(ValueError):
            page_items(
                [1, 2, 3],
                page=-1,
                page_size=2,
            )

    def test_page_items_rejects_non_positive_page_size(self):
        with self.assertRaises(ValueError):
            page_items(
                [1, 2, 3],
                page=0,
                page_size=0,
            )

    def test_page_count(self):
        self.assertEqual(
            page_count(0, 10),
            0,
        )

        self.assertEqual(
            page_count(1, 10),
            1,
        )

        self.assertEqual(
            page_count(10, 10),
            1,
        )

        self.assertEqual(
            page_count(11, 10),
            2,
        )

        self.assertEqual(
            page_count(25, 10),
            3,
        )

    def test_page_count_rejects_negative_item_count(self):
        with self.assertRaises(ValueError):
            page_count(
                -1,
                10,
            )

    def test_page_count_rejects_non_positive_page_size(self):
        with self.assertRaises(ValueError):
            page_count(
                10,
                0,
            )


if __name__ == "__main__":
    unittest.main()
