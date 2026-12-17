import tempfile
import unittest
from pathlib import Path

from library import Book, Library, Member


class LibraryTests(unittest.TestCase):
    def setUp(self) -> None:
        """Create a temporary library with sample books and members."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.data_file = Path(self.temp_dir.name) / "library.json"
        self.library = Library(self.data_file)
        self.library.add_book(Book("The Hobbit", "J.R.R. Tolkien", "9780007525492", "Fantasy"))
        self.library.add_book(Book("The Fellowship of the Ring", "J.R.R. Tolkien", "9780261103573", "Fantasy"))
        self.library.add_member(Member("M001", "Alex Reader", []))
        self.library.add_member(Member("M002", "Sam Student", []))
        self.library.add_member(Member("M003", "Taylor Tutor", []))

    def tearDown(self) -> None:
        """Remove the temporary library directory."""
        self.temp_dir.cleanup()

    def test_search_indexes_match_each_book_field(self) -> None:
        """Verify searches against every supported book field."""
        self.assertEqual(["9780007525492"], [book.isbn for book in self.library.search_books("title", "the hobbit")])
        self.assertEqual(2, len(self.library.search_books("author", "J.R.R. Tolkien")))
        self.assertEqual(["9780261103573"], [book.isbn for book in self.library.search_books("isbn", "9780261103573")])
        self.assertEqual(2, len(self.library.search_books("genre", "fantasy")))
        self.assertEqual(2, len(self.library.search_books("available", "yes")))

    def test_waitlist_is_served_in_order_when_book_is_returned(self) -> None:
        """Verify waitlisted members are assigned a returned book in FIFO order."""
        isbn = "9780007525492"
        self.library.borrow_book("M001", isbn)
        self.library.borrow_book("M002", isbn)
        self.library.borrow_book("M003", isbn)

        message = self.library.return_book("M001", isbn)

        self.assertIn("Sam Student", message)
        self.assertEqual([isbn], self.library.member_details("M002").books_borrowed)
        self.assertEqual(["M003"], [member.member_id for member in self.library.waitlist_for(isbn)])
        self.assertFalse(self.library.get_availability(isbn))

    def test_persistence_restores_records_waitlists_and_search_indexes(self) -> None:
        """Verify persisted records, waitlists, and indexes restore on reload."""
        isbn = "9780007525492"
        self.library.borrow_book("M001", isbn)
        self.library.borrow_book("M002", isbn)

        restored = Library(self.data_file)

        self.assertEqual("Alex Reader", restored.member_details("M001").name)
        self.assertEqual(["M002"], [member.member_id for member in restored.waitlist_for(isbn)])
        self.assertEqual(["9780261103573"], [book.isbn for book in restored.search_books("title", "the fellowship of the ring")])

    def test_duplicate_isbn_and_unknown_search_fields_are_rejected(self) -> None:
        """Verify duplicate ISBNs and unsupported search fields are rejected."""
        with self.assertRaises(ValueError):
            self.library.add_book(Book("Different book", "An Author", "9780007525492", "Fiction"))
        with self.assertRaises(ValueError):
            self.library.search_books("publisher", "Example Press")

    def test_random_data_generation_adds_and_persists_requested_maximum(self) -> None:
        """Verify random data generation stays within limits and persists."""
        book_count, member_count = self.library.generate_random_data(1, 1)

        self.assertEqual((1, 1), (book_count, member_count))
        self.assertIn("DEMO-000001", self.library.books)
        self.assertIn("DEMO-000001", self.library.members)
        restored = Library(self.data_file)
        self.assertIn("DEMO-000001", restored.books)
        self.assertIn("DEMO-000001", restored.members)

    def test_random_data_generation_rejects_non_positive_maximum(self) -> None:
        """Verify random data generation rejects zero limits."""
        with self.assertRaises(ValueError):
            self.library.generate_random_data(0, 1)

    def test_delete_book_removes_search_and_borrow_analytics_records(self) -> None:
        """Verify deleting a book clears its indexes and analytics."""
        isbn = "9780007525492"
        self.library.borrow_book("M001", isbn)
        self.library.return_book("M001", isbn)

        self.library.delete_book(isbn)

        self.assertNotIn(isbn, self.library.books)
        self.assertEqual([], self.library.search_books("isbn", isbn))
        self.assertEqual([], self.library.most_borrowed())
        self.assertNotIn(isbn, Library(self.data_file).books)

    def test_delete_book_rejects_a_book_that_is_on_loan(self) -> None:
        """Verify a borrowed book cannot be deleted."""
        isbn = "9780007525492"
        self.library.borrow_book("M001", isbn)

        with self.assertRaises(ValueError):
            self.library.delete_book(isbn)

        self.assertIn(isbn, self.library.books)

    def test_delete_member_rejects_borrowers_and_cleans_waitlists(self) -> None:
        """Verify active borrowers and waitlist entries are handled safely."""
        isbn = "9780007525492"
        self.library.borrow_book("M001", isbn)
        self.library.borrow_book("M002", isbn)

        with self.assertRaises(ValueError):
            self.library.delete_member("M001")

        self.library.delete_member("M002")

        self.assertNotIn("M002", self.library.members)
        self.assertEqual([], self.library.waitlist_for(isbn))
        restored = Library(self.data_file)
        self.assertNotIn("M002", restored.members)
        self.assertEqual([], restored.waitlist_for(isbn))

    def test_borrow_analytics_count_only_actual_loans(self) -> None:
        """Verify rankings count completed borrow operations, not waitlist joins."""
        self.library.borrow_book("M001", "9780007525492")
        self.library.return_book("M001", "9780007525492")
        self.library.borrow_book("M002", "9780007525492")
        self.library.borrow_book("M003", "9780007525492")
        self.assertEqual([("The Hobbit", 2)], [(book.title, count) for book, count in self.library.most_borrowed()])


if __name__ == "__main__":
    unittest.main()
