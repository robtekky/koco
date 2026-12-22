import re
import unicodedata
from dataclasses import dataclass, field
from difflib import SequenceMatcher


@dataclass(frozen=True)
class GridBook:
    book_id: int
    title: str
    authors: str
    collections: frozenset[str]
    _normalized_title: str = field(init=False, repr=False, compare=False)
    _normalized_authors: str = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "_normalized_title", _normalize(self.title))
        object.__setattr__(self, "_normalized_authors", _normalize(self.authors))


class CollectionGridState:
    """
    In-memory editable state for the collection grid.

    The grid reads the current Calibre state and keeps all edits in memory
    until the user presses Apply.
    """

    def __init__(
        self,
        books: list[GridBook],
        collections: set[str],
        excluded_collections: set[str],
    ) -> None:
        self._books: dict[int, GridBook] = {book.book_id: book for book in books}

        self._original_memberships: dict[int, frozenset[str]] = {
            book.book_id: book.collections for book in books
        }

        self._memberships: dict[int, set[str]] = {
            book.book_id: set(book.collections) for book in books
        }

        self._collections: set[str] = set(collections)

        self._excluded_collections: set[str] = set(
            excluded_collections,
        )

        self._original_collections: set[str] = set(collections)

        self._new_collections: set[str] = set()

        self._removed_collections: set[str] = set()

        self._cached_books: list[GridBook] | None = None

    @property
    def books(self) -> list[GridBook]:
        if self._cached_books is None:
            self._cached_books = [
                GridBook(
                    book_id=book.book_id,
                    title=book.title,
                    authors=book.authors,
                    collections=frozenset(
                        self._memberships[book.book_id],
                    ),
                )
                for book in self._books.values()
            ]
        return list(self._cached_books)

    @property
    def collections(self) -> set[str]:
        return set(self._collections)

    @property
    def new_collections(self) -> set[str]:
        return set(self._new_collections)

    @property
    def removed_collections(self) -> set[str]:
        return set(self._removed_collections)

    @property
    def excluded_collections(self) -> set[str]:
        return set(self._excluded_collections)

    @property
    def book_count(self) -> int:
        return len(self._books)

    @property
    def collection_count(self) -> int:
        return len(self._collections)

    def add_collection(
        self,
        collection_name: str,
    ) -> str:
        """
        Add a new collection to the grid.

        The returned name is the normalized value actually stored.
        """

        normalized_name = collection_name.strip()

        if not normalized_name:
            raise ValueError(
                "Collection name cannot be empty",
            )

        existing_names = {name.casefold(): name for name in self._collections}

        existing_name = existing_names.get(
            normalized_name.casefold(),
        )

        if existing_name is not None:
            raise ValueError(
                f'Collection "{existing_name}" already exists',
            )

        removed_names = {name.casefold(): name for name in self._removed_collections}

        removed_name = removed_names.get(
            normalized_name.casefold(),
        )

        if removed_name is not None:
            self._removed_collections.remove(
                removed_name,
            )

            self._collections.add(
                removed_name,
            )

            return removed_name

        self._collections.add(
            normalized_name,
        )

        self._new_collections.add(
            normalized_name,
        )

        return normalized_name

    def remove_collection(
        self,
        collection_name: str,
    ) -> None:
        """
        Explicitly remove a collection from the grid.

        The removal is kept as a pending explicit operation until Apply.
        """

        if collection_name not in self._collections:
            raise KeyError(
                f'Unknown collection "{collection_name}"',
            )

        if collection_name in self._excluded_collections:
            raise ValueError(
                f'Collection "{collection_name}" is excluded and cannot be removed',
            )

        self._collections.remove(
            collection_name,
        )

        if collection_name in self._new_collections:
            self._new_collections.remove(
                collection_name,
            )
        else:
            self._removed_collections.add(
                collection_name,
            )

        for memberships in self._memberships.values():
            memberships.discard(
                collection_name,
            )

        self._cached_books = None

    def is_member(
        self,
        book_id: int,
        collection_name: str,
    ) -> bool:
        """
        Return whether a book currently belongs to a collection.
        """

        memberships = self._memberships.get(book_id)

        if memberships is None:
            raise KeyError(
                f"Unknown book ID: {book_id}",
            )

        return collection_name in memberships

    def set_membership(
        self,
        book_id: int,
        collection_name: str,
        value: bool,
    ) -> None:
        """
        Set a book's current membership in a collection.
        """

        memberships = self._memberships.get(book_id)

        if memberships is None:
            raise KeyError(
                f"Unknown book ID: {book_id}",
            )

        if collection_name not in self._collections:
            raise KeyError(
                f'Unknown collection "{collection_name}"',
            )

        if collection_name in self._excluded_collections:
            raise ValueError(
                f'Collection "{collection_name}" is excluded and cannot be modified',
            )

        if value:
            memberships.add(collection_name)
        else:
            memberships.discard(collection_name)

        self._cached_books = None

    def toggle_membership(
        self,
        book_id: int,
        collection_name: str,
    ) -> bool:
        """
        Toggle a book's membership.

        Return the new membership state.
        """

        new_value = not self.is_member(
            book_id,
            collection_name,
        )

        self.set_membership(
            book_id,
            collection_name,
            new_value,
        )

        return new_value

    def changed_books(self) -> set[int]:
        """
        Return the IDs of books whose membership changed.
        """

        return {
            book_id
            for book_id, memberships in self._memberships.items()
            if frozenset(memberships) != self._original_memberships[book_id]
        }

    def pending_memberships(self) -> dict[int, set[str]]:
        """
        Return the complete current membership state for changed books.
        """

        return {
            book_id: set(self._memberships[book_id]) for book_id in self.changed_books()
        }

    def pending_change_count(self) -> int:
        """
        Return the number of pending changes.
        """

        count = len(
            self._new_collections,
        )

        count += len(
            self._removed_collections,
        )

        for book_id in self.changed_books():
            original = self._original_memberships[book_id]
            current = self._memberships[book_id]

            count += len(
                original.symmetric_difference(current),
            )

        return count

    def has_pending_changes(self) -> bool:
        """
        Return whether Apply would have anything to write.
        """

        return bool(
            self.changed_books() or self._new_collections or self._removed_collections
        )

    def commit(self) -> None:
        """
        Make the current state the new baseline after Apply.
        """

        self._original_memberships = {
            book_id: frozenset(memberships)
            for book_id, memberships in self._memberships.items()
        }

        self._original_collections = set(
            self._collections,
        )

        self._new_collections.clear()
        self._removed_collections.clear()

    def cancel_changes(self) -> None:
        """
        Discard all changes made in the grid.
        """

        self._memberships = {
            book_id: set(memberships)
            for book_id, memberships in self._original_memberships.items()
        }

        self._collections = set(
            self._original_collections,
        )

        self._new_collections.clear()
        self._removed_collections.clear()
        self._cached_books = None

    def original_memberships(self) -> dict[int, frozenset[str]]:
        return {
            book_id: frozenset(collections)
            for book_id, collections in self._original_memberships.items()
        }

    def current_memberships(self) -> dict[int, set[str]]:
        return {
            book_id: set(collections)
            for book_id, collections in self._memberships.items()
        }

    def build_pending_state(
        self,
    ) -> tuple[
        dict[int, frozenset[str]],
        dict[int, set[str]],
        set[str],
        set[str],
        set[str],
    ]:
        return (
            self.original_memberships(),
            self.current_memberships(),
            self.collections,
            self.new_collections,
            self.removed_collections,
        )


def _normalize(text: str) -> str:
    text = unicodedata.normalize(
        "NFKD",
        text,
    )

    text = "".join(
        character for character in text if not unicodedata.combining(character)
    )

    text = text.casefold()

    return re.sub(
        r"[^a-z0-9]+",
        " ",
        text,
    ).strip()


def fuzzy_score(
    query: str,
    text: str,
    *,
    normalized_text: str | None = None,
) -> float:
    """
    Return a fuzzy-match score between 0.0 and 1.0.

    Exact matches, prefixes, substring matches and word prefixes receive
    priority over weaker fuzzy matches.
    """

    normalized_query = _normalize(query)

    if not normalized_query:
        return 1.0

    target = _normalize(text) if normalized_text is None else normalized_text

    if not target:
        return 0.0

    if normalized_query == target:
        return 1.0

    if target.startswith(normalized_query):
        return 0.95

    if normalized_query in target:
        return 0.90

    words = target.split()

    if any(word.startswith(normalized_query) for word in words):
        return 0.85

    fuzzy_ratio = SequenceMatcher(
        None,
        normalized_query,
        target,
    ).ratio()

    if len(normalized_query) <= 4:
        return fuzzy_ratio if fuzzy_ratio >= 0.75 else 0.0

    return fuzzy_ratio


def book_search_score(
    query: str,
    book: GridBook,
) -> float:
    """
    Score a book using title and author matches.
    """

    if not query.strip():
        return 1.0

    title_score = fuzzy_score(
        query,
        book.title,
        normalized_text=book._normalized_title,
    )

    author_score = fuzzy_score(
        query,
        book.authors,
        normalized_text=book._normalized_authors,
    )

    return max(
        title_score,
        author_score * 0.8,
    )


def collection_search_score(
    query: str,
    collection_name: str,
) -> float:
    return fuzzy_score(
        query,
        collection_name,
    )


def filter_books(
    books: list[GridBook],
    query: str,
    minimum_score: float = 0.45,
) -> list[GridBook]:
    """
    Return books matching the query, ordered by relevance.
    """

    if not query.strip():
        return sorted(
            books,
            key=lambda book: (
                book.title.casefold(),
                book.authors.casefold(),
            ),
        )

    scored_books = [
        (
            book_search_score(
                query,
                book,
            ),
            book,
        )
        for book in books
    ]

    return [
        book
        for score, book in sorted(
            scored_books,
            key=lambda item: (
                -item[0],
                item[1].title.casefold(),
                item[1].authors.casefold(),
            ),
        )
        if score >= minimum_score
    ]


def filter_collections(
    collections: list[str],
    query: str,
    minimum_score: float = 0.45,
) -> list[str]:
    """
    Return collection names matching the query, ordered by relevance.
    """

    if not query.strip():
        return sorted(
            collections,
            key=str.casefold,
        )

    scored_collections = [
        (
            collection_search_score(
                query,
                collection,
            ),
            collection,
        )
        for collection in collections
    ]

    return [
        collection
        for score, collection in sorted(
            scored_collections,
            key=lambda item: (
                -item[0],
                item[1].casefold(),
            ),
        )
        if score >= minimum_score
    ]


def page_items[T](
    items: list[T],
    page: int,
    page_size: int,
) -> list[T]:
    """
    Return one zero-based page of items.
    """

    if page < 0:
        raise ValueError(
            "page must be non-negative",
        )

    if page_size <= 0:
        raise ValueError(
            "page_size must be positive",
        )

    start = page * page_size
    end = start + page_size

    return items[start:end]


def page_count(
    item_count: int,
    page_size: int,
) -> int:
    """
    Return the number of pages required for a given item count.
    """

    if item_count < 0:
        raise ValueError(
            "item_count must be non-negative",
        )

    if page_size <= 0:
        raise ValueError(
            "page_size must be positive",
        )

    if item_count == 0:
        return 0

    return (item_count + page_size - 1) // page_size
