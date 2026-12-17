"""The Core data structures and operations for the Newcastle College Library prototype."""

from __future__ import annotations

import json
import os
import random
import tempfile
from collections import Counter, defaultdict, deque
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class Book:
    title: str
    author: str
    isbn: str
    genre: str
    available: bool = True


@dataclass
class Member:
    member_id: str
    name: str
    books_borrowed: list[str]
    fines: float = 0.0


class Library:
    """In-memory library indexes with atomic JSON-file persistence."""

    SEARCHABLE_FIELDS = ("title", "author", "isbn", "genre", "available")

    def __init__(self, data_file: str | Path = "data/library.json") -> None:
        """Initialize library collections, search indexes, and load saved data."""
        self.data_file = Path(data_file)
        self.books: dict[str, Book] = {}
        self.members: dict[str, Member] = {}
        self.waitlists: dict[str, deque[str]] = defaultdict(deque)
        self.borrow_counts: Counter[str] = Counter()
        self._indexes: dict[str, dict[str | bool, set[str]]] = {
            field: defaultdict(set) for field in self.SEARCHABLE_FIELDS
        }
        self._load()

    @staticmethod
    def _normalise(value: str) -> str:
        """Trim and case-fold text for consistent search and indexing."""
        return value.strip().casefold()

    @classmethod
    def _search_key(cls, field: str, value: str | bool) -> str | bool:
        """Validate and convert a search value into its normalized index key."""
        if field == "available":
            if isinstance(value, bool):
                return value
            normalised = cls._normalise(value)
            if normalised not in ("true", "false", "yes", "no", "available", "unavailable"):
                raise ValueError("Availability must be true/false, yes/no, or available/unavailable.")
            return normalised in ("true", "yes", "available")
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Search value cannot be empty.")
        return cls._normalise(value)

    def _index_book(self, book: Book) -> None:
        """Add a book's values to every relevant search index."""
        for field in self.SEARCHABLE_FIELDS:
            value = getattr(book, field)
            key = self._normalise(value) if isinstance(value, str) else value
            self._indexes[field][key].add(book.isbn)

    def _rebuild_indexes(self) -> None:
        """Clear and rebuild all search indexes from the current book collection."""
        self._indexes = {field: defaultdict(set) for field in self.SEARCHABLE_FIELDS}
        for book in self.books.values():
            self._index_book(book)

    def _load(self) -> None:
        """Read and restore library records from the JSON data file."""
        if not self.data_file.exists():
            return
        try:
            data = json.loads(self.data_file.read_text(encoding="utf-8"))
            books = [Book(**record) for record in data.get("books", [])]
            members = [Member(**record) for record in data.get("members", [])]
            self.books = {book.isbn: book for book in books}
            self.members = {member.member_id: member for member in members}
            self.waitlists = defaultdict(
                deque,
                {isbn: deque(member_ids) for isbn, member_ids in data.get("waitlists", {}).items()},
            )
            self.borrow_counts = Counter(data.get("borrow_counts", {}))
            self._rebuild_indexes()
        except (OSError, json.JSONDecodeError, TypeError, KeyError) as error:
            raise ValueError(f"Could not load library data from {self.data_file}: {error}") from error

    def _save(self) -> None:
        """Write the complete library state to JSON atomically."""
        data = {
            "books": [asdict(book) for book in self.books.values()],
            "members": [asdict(member) for member in self.members.values()],
            "waitlists": {isbn: list(queue) for isbn, queue in self.waitlists.items() if queue},
            "borrow_counts": dict(self.borrow_counts),
        }
        self.data_file.parent.mkdir(parents=True, exist_ok=True)
        temp_path: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                "w", encoding="utf-8", dir=self.data_file.parent, delete=False
            ) as temp_file:
                temp_path = temp_file.name
                json.dump(data, temp_file, indent=2)
                temp_file.write("\n")
                temp_file.flush()
                os.fsync(temp_file.fileno())
            os.replace(temp_path, self.data_file)
        except OSError:
            if temp_path is not None and os.path.exists(temp_path):
                os.unlink(temp_path)
            raise

    def add_book(self, book: Book) -> None:
        """Validate, add, index, and persist a book."""
        if not all((book.title.strip(), book.author.strip(), book.isbn.strip(), book.genre.strip())):
            raise ValueError("Title, author, ISBN, and genre are required.")
        if book.isbn in self.books:
            raise ValueError(f"A book with ISBN {book.isbn} already exists.")
        self.books[book.isbn] = book
        self._index_book(book)
        self._save()

    def add_member(self, member: Member) -> None:
        """Validate, add, and persist a library member."""
        if not member.member_id.strip() or not member.name.strip():
            raise ValueError("Member ID and name are required.")
        if member.member_id in self.members:
            raise ValueError(f"Member ID {member.member_id} already exists.")
        if member.fines < 0:
            raise ValueError("Fines cannot be negative.")
        self.members[member.member_id] = member
        self._save()

    def delete_book(self, isbn: str) -> None:
        """Delete an available book and remove its waitlist and analytics."""
        book = self._get_book(isbn)
        if not book.available:
            raise ValueError(f"Cannot delete book {isbn} while it is borrowed.")
        del self.books[isbn]
        self.waitlists.pop(isbn, None)
        self.borrow_counts.pop(isbn, None)
        self._rebuild_indexes()
        self._save()

    def delete_member(self, member_id: str) -> None:
        """Delete a member with no loans and remove them from waitlists."""
        member = self._get_member(member_id)
        if member.books_borrowed:
            raise ValueError(f"Cannot delete member {member_id} while they have borrowed books.")
        del self.members[member_id]
        for isbn, queue in list(self.waitlists.items()):
            remaining = deque(waiting_id for waiting_id in queue if waiting_id != member_id)
            if remaining:
                self.waitlists[isbn] = remaining
            else:
                del self.waitlists[isbn]
        self._save()

    def generate_random_data(
        self, max_books: int = 100, max_members: int = 100
    ) -> tuple[int, int]:
        """Generate random demonstration books and members within the limits."""
        if max_books < 1 or max_members < 1:
            raise ValueError("Maximum book and member counts must be at least one.")

        authors = ("A. Morgan", "J. Taylor", "R. Singh", "C. Bennett", "L. Parker")
        genres = ("Adventure", "Fantasy", "Mystery", "Science Fiction", "History")
        first_names = ("Alex", "Sam", "Taylor", "Jordan", "Casey", "Morgan")
        last_names = ("Reader", "Parker", "Reed", "Hayes", "Brooks", "Patel")
        book_count = random.randint(1, max_books)
        member_count = random.randint(1, max_members)

        next_book_number = 1
        for _ in range(book_count):
            while f"DEMO-{next_book_number:06d}" in self.books:
                next_book_number += 1
            number = next_book_number
            self.add_book(
                Book(
                    title=f"{random.choice(('The Hidden', 'A Journey Through', 'Beyond the'))} "
                    f"{random.choice(('Library', 'Stars', 'Forest', 'Clock'))} {number}",
                    author=random.choice(authors),
                    isbn=f"DEMO-{number:06d}",
                    genre=random.choice(genres),
                )
            )
            next_book_number += 1

        next_member_number = 1
        for _ in range(member_count):
            while f"DEMO-{next_member_number:06d}" in self.members:
                next_member_number += 1
            number = next_member_number
            self.add_member(
                Member(
                    member_id=f"DEMO-{number:06d}",
                    name=f"{random.choice(first_names)} {random.choice(last_names)}",
                    books_borrowed=[],
                )
            )
            next_member_number += 1

        return book_count, member_count

    def search_books(self, field: str, value: str | bool) -> list[Book]:
        """Return books matching a normalized value for a searchable field."""
        if field not in self.SEARCHABLE_FIELDS:
            raise ValueError(f"Search field must be one of: {', '.join(self.SEARCHABLE_FIELDS)}.")
        key = self._search_key(field, value)
        isbns = self._indexes[field].get(key, set())
        return sorted((self.books[isbn] for isbn in isbns), key=lambda book: (book.title.casefold(), book.isbn))

    def get_availability(self, isbn: str) -> bool:
        """Return whether a book is available or raise if it is unknown."""
        try:
            return self.books[isbn].available
        except KeyError as error:
            raise ValueError(f"No book with ISBN {isbn} exists.") from error

    def borrow_book(self, member_id: str, isbn: str) -> str:
        """Loan an available book or add the member to its waitlist."""
        member = self._get_member(member_id)
        book = self._get_book(isbn)
        if isbn in member.books_borrowed:
            raise ValueError(f"Member {member_id} already has this book.")
        if not book.available:
            queue = self.waitlists[isbn]
            if member_id not in queue:
                queue.append(member_id)
                self._save()
                return f"{book.title} is unavailable; {member.name} has been added to the waitlist."
            return f"{member.name} is already on the waitlist for {book.title}."
        book.available = False
        member.books_borrowed.append(isbn)
        self.borrow_counts[isbn] += 1
        self._rebuild_indexes()
        self._save()
        return f"{member.name} borrowed {book.title}."

    def return_book(self, member_id: str, isbn: str) -> str:
        """Process a return and automatically assign the book to the next waiter."""
        member = self._get_member(member_id)
        book = self._get_book(isbn)
        if isbn not in member.books_borrowed:
            raise ValueError(f"Member {member_id} does not have this book.")
        member.books_borrowed.remove(isbn)
        queue = self.waitlists[isbn]
        while queue:
            next_member_id = queue.popleft()
            next_member = self.members.get(next_member_id)
            if next_member is not None and isbn not in next_member.books_borrowed:
                next_member.books_borrowed.append(isbn)
                self.borrow_counts[isbn] += 1
                book.available = False
                self._rebuild_indexes()
                self._save()
                return f"{member.name} returned {book.title}; it is now checked out to {next_member.name} from the waitlist."
        book.available = True
        self._rebuild_indexes()
        self._save()
        return f"{member.name} returned {book.title}; it is now available."

    def add_fine(self, member_id: str, amount: float) -> None:
        """Add a positive fine to a member and persist the updated balance."""
        member = self._get_member(member_id)
        if amount <= 0:
            raise ValueError("Fine amount must be greater than zero.")
        member.fines = round(member.fines + amount, 2)
        self._save()

    def most_borrowed(self, limit: int = 10) -> list[tuple[Book, int]]:
        """Return the most-borrowed books, ordered by count and title."""
        if limit < 1:
            raise ValueError("Limit must be at least one.")
        ranked = sorted(
            self.borrow_counts.items(),
            key=lambda item: (-item[1], self.books[item[0]].title.casefold()),
        )
        return [(self.books[isbn], count) for isbn, count in ranked[:limit] if isbn in self.books]

    def member_details(self, member_id: str) -> Member:
        """Return the details for a member ID."""
        return self._get_member(member_id)

    def waitlist_for(self, isbn: str) -> list[Member]:
        """Return the ordered list of members waiting for a book."""
        self._get_book(isbn)
        return [self.members[member_id] for member_id in self.waitlists[isbn] if member_id in self.members]

    def _get_book(self, isbn: str) -> Book:
        """Look up a book by ISBN or raise a descriptive error."""
        try:
            return self.books[isbn]
        except KeyError as error:
            raise ValueError(f"No book with ISBN {isbn} exists.") from error

    def _get_member(self, member_id: str) -> Member:
        """Look up a member by ID or raise a descriptive error."""
        try:
            return self.members[member_id]
        except KeyError as error:
            raise ValueError(f"No member with ID {member_id} exists.") from error
