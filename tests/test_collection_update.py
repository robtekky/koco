import unittest

from collection_update import (
    build_collection_update,
    normalize_semantics,
    normalize_structure,
    normalize_update,
)


class TestNormalizeSemantics(unittest.TestCase):
    def test_removes_memberships_of_removed_collection(self):
        payload = {
            "add_collections": {"Nueva"},
            "remove_collections": {"Ficcion"},
            "add": {
                "Nueva": {"A.epub", "B.epub"},
                "Novela": {"C.epub"},
                "Ficcion": {"D.epub"},
            },
            "remove": {
                "Ficcion": {"E.epub"},
                "Historia": {"F.epub"},
            },
        }

        result = normalize_semantics(payload)

        self.assertEqual(
            result,
            {
                "remove_collections": {"Ficcion"},
                "add": {
                    "Nueva": {"A.epub", "B.epub"},
                    "Novela": {"C.epub"},
                },
                "remove": {
                    "Historia": {"F.epub"},
                },
            },
        )

    def test_removes_explicit_creation_when_books_are_added(self):
        payload = {
            "add_collections": {"Nueva", "Vacia"},
            "add": {
                "Nueva": {"A.epub", "B.epub"},
            },
        }

        result = normalize_semantics(payload)

        self.assertEqual(
            result,
            {
                "add_collections": {"Vacia"},
                "add": {
                    "Nueva": {"A.epub", "B.epub"},
                },
            },
        )

    def test_preserves_explicit_creation_for_empty_collection(self):
        payload = {
            "add_collections": {"Vacia"},
        }

        result = normalize_semantics(payload)

        self.assertEqual(
            result,
            {
                "add_collections": {"Vacia"},
            },
        )

    def test_preserves_independent_operations(self):
        payload = {
            "add": {
                "Nueva": {"A.epub"},
            },
            "remove": {
                "Vieja": {"B.epub"},
            },
            "add_collections": {"Otra"},
            "remove_collections": {"Eliminada"},
        }

        result = normalize_semantics(payload)

        self.assertEqual(result, payload)


class TestNormalizeStructure(unittest.TestCase):
    def test_removes_empty_top_level_containers(self):
        payload = {
            "add": {},
            "remove": {},
            "add_collections": set(),
            "remove_collections": set(),
        }

        result = normalize_structure(payload)

        self.assertEqual(result, {})

    def test_removes_empty_nested_membership_sets(self):
        payload = {
            "add": {
                "Nueva": set(),
                "Novela": {"A.epub"},
            },
            "remove": {
                "Historia": set(),
            },
        }

        result = normalize_structure(payload)

        self.assertEqual(
            result,
            {
                "add": {
                    "Novela": {"A.epub"},
                },
            },
        )

    def test_does_not_apply_semantic_rules(self):
        payload = {
            "add": {
                "Ficcion": {"A.epub"},
            },
            "remove_collections": {"Ficcion"},
        }

        result = normalize_structure(payload)

        self.assertEqual(
            result,
            {
                "add": {
                    "Ficcion": {"A.epub"},
                },
                "remove_collections": {"Ficcion"},
            },
        )


class TestNormalizeUpdate(unittest.TestCase):
    def test_full_normalization_matches_contract(self):
        payload = {
            "add_collections": {"Nueva"},
            "remove_collections": {"Ficcion"},
            "add": {
                "Nueva": {"A.epub", "B.epub"},
                "Novela": {"C.epub"},
                "Ficcion": {"D.epub"},
            },
            "remove": {
                "Ficcion": {"E.epub"},
            },
        }

        result = normalize_update(payload)

        self.assertEqual(
            result,
            {
                "add": {
                    "Nueva": {"A.epub", "B.epub"},
                    "Novela": {"C.epub"},
                },
                "remove_collections": {"Ficcion"},
            },
        )

    def test_returns_empty_payload_when_nothing_remains(self):
        payload = {
            "add": {},
            "remove": {},
            "add_collections": set(),
            "remove_collections": set(),
        }

        result = normalize_update(payload)

        self.assertEqual(result, {})

    def test_does_not_modify_input(self):
        payload = {
            "add_collections": {"Nueva"},
            "remove_collections": {"Ficcion"},
            "add": {
                "Nueva": {"A.epub"},
                "Ficcion": {"B.epub"},
            },
            "remove": {
                "Ficcion": {"C.epub"},
            },
        }

        original = {
            "add_collections": {"Nueva"},
            "remove_collections": {"Ficcion"},
            "add": {
                "Nueva": {"A.epub"},
                "Ficcion": {"B.epub"},
            },
            "remove": {
                "Ficcion": {"C.epub"},
            },
        }

        normalize_update(payload)

        self.assertEqual(payload, original)


class TestBuildCollectionUpdate(unittest.TestCase):
    def test_builds_membership_additions_and_removals(self):
        original_memberships = {
            1: frozenset({"Ficcion"}),
            2: frozenset({"Historia"}),
        }

        current_memberships = {
            1: {"Ficcion", "Favoritos"},
            2: set(),
        }

        book_lpaths = {
            1: "Book One.epub",
            2: "Book Two.epub",
        }

        result = build_collection_update(
            original_memberships,
            current_memberships,
            set(),
            set(),
            book_lpaths,
        )

        self.assertEqual(
            result,
            {
                "add": {
                    "Favoritos": {"Book One.epub"},
                },
                "remove": {
                    "Historia": {"Book Two.epub"},
                },
            },
        )

    def test_ignores_books_without_device_lpath(self):
        original_memberships = {
            1: frozenset({"Ficcion"}),
        }

        current_memberships = {
            1: {"Ficcion", "Favoritos"},
        }

        result = build_collection_update(
            original_memberships,
            current_memberships,
            set(),
            set(),
            {},
        )

        self.assertEqual(
            result,
            {},
        )

    def test_includes_new_and_removed_collections(self):
        result = build_collection_update(
            {},
            {},
            {"Nueva"},
            {"Vieja"},
            {},
        )

        self.assertEqual(
            result,
            {
                "add_collections": {"Nueva"},
                "remove_collections": {"Vieja"},
            },
        )
