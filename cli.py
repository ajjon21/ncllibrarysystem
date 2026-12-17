"""This is the Terminal interface for the Newcastle College Library prototype."""

from __future__ import annotations

from pathlib import Path

from library import Book, Library, Member


def _show_book(book: Book) -> None:
    """Print one book with its title, author, ISBN, genre, and availability."""
    availability = "Available" if book.available else "On loan"
    print(f"{book.title} | {book.author} | ISBN {book.isbn} | {book.genre} | {availability}")


def _show_books(books: list[Book]) -> None:
    """Print a list of books or a message when no matches are found."""
    if not books:
        print("No matching books found.")
        return
    for book in books:
        _show_book(book)


def _prompt_book(library: Library) -> str:
    """Prompt for an ISBN and check whether the entered book exists."""
    isbn = input("ISBN: ").strip()
    library.get_availability(isbn)
    return isbn


def run(library: Library) -> None:
    """Run the terminal menu and handle library actions until exit."""
    actions = {
        "1": "Add a book",
        "2": "Register a member",
        "3": "Search books",
        "4": "Check availability",
        "5": "Borrow a book",
        "6": "Return a book",
        "7": "View most borrowed books",
        "8": "View member details",
        "9": "View a book waitlist",
        "10": "Add a fine",
        "11": "Generate random books and members",
        "12": "Delete a book",
        "13": "Delete a member",
        "0": "Save and exit",
    }
    while True:
        print("\nNewcastle College Library")
        for key, label in actions.items():
            print(f"{key}. {label}")
        choice = input("Choose an option: ").strip()
        try:
            if choice == "1":
                library.add_book(
                    Book(
                        title=input("Title: ").strip(),
                        author=input("Author: ").strip(),
                        isbn=input("ISBN: ").strip(),
                        genre=input("Genre: ").strip(),
                    )
                )
                print("Book added.")
            elif choice == "2":
                library.add_member(
                    Member(
                        member_id=input("Member ID: ").strip(),
                        name=input("Name: ").strip(),
                        books_borrowed=[],
                    )
                )
                print("Member registered.")
            elif choice == "3":
                field = input("Search by title, author, isbn, genre, or available: ").strip().casefold()
                value = input("Search value: ").strip()
                _show_books(library.search_books(field, value))
            elif choice == "4":
                isbn = _prompt_book(library)
                print("Available." if library.get_availability(isbn) else "Currently on loan.")
            elif choice == "5":
                member_id = input("Member ID: ").strip()
                isbn = _prompt_book(library)
                print(library.borrow_book(member_id, isbn))
            elif choice == "6":
                member_id = input("Member ID: ").strip()
                isbn = _prompt_book(library)
                print(library.return_book(member_id, isbn))
            elif choice == "7":
                for rank, (book, count) in enumerate(library.most_borrowed(), start=1):
                    print(f"{rank}. {book.title} ({book.isbn}) — {count} loan(s)")
            elif choice == "8":
                member = library.member_details(input("Member ID: ").strip())
                borrowed = ", ".join(member.books_borrowed) or "None"
                print(f"{member.name} | ID {member.member_id} | Borrowed: {borrowed} | Fines: £{member.fines:.2f}")
            elif choice == "9":
                for member in library.waitlist_for(_prompt_book(library)):
                    print(f"{member.name} ({member.member_id})")
            elif choice == "10":
                member_id = input("Member ID: ").strip()
                amount = float(input("Fine amount (£): ").strip())
                library.add_fine(member_id, amount)
                print("Fine added.")
            elif choice == "11":
                max_books = int(input("Maximum random books to add (default 100): ").strip() or "100")
                max_members = int(input("Maximum random members to add (default 100): ").strip() or "100")
                books_added, members_added = library.generate_random_data(max_books, max_members)
                print(f"Added {books_added} random book(s) and {members_added} random member(s).")
            elif choice == "12":
                isbn = input("ISBN of the book to delete: ").strip()
                if input(f"Delete book {isbn}? (y/N): ").strip().casefold() == "y":
                    library.delete_book(isbn)
                    print("Book deleted.")
                else:
                    print("Deletion cancelled.")
            elif choice == "13":
                member_id = input("ID of the member to delete: ").strip()
                if input(f"Delete member {member_id}? (y/N): ").strip().casefold() == "y":
                    library.delete_member(member_id)
                    print("Member deleted.")
                else:
                    print("Deletion cancelled.")
            elif choice == "0":
                print("Goodbye.")
                return
            else:
                print("Please choose a listed option.")
        except (ValueError, OSError) as error:
            print(f"Error: {error}")


def main() -> None:
    """Load the library data file and start the terminal interface."""
    data_file = Path(__file__).parent / "data" / "library.json"
    try:
        library = Library(data_file)
    except (ValueError, OSError) as error:
        raise SystemExit(f"Could not start the library system: {error}") from error
    run(library)


if __name__ == "__main__":
    main()
