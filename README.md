# Newcastle College Library Prototype

A standard-library-only Python terminal app for managing a small library. Books and members are held in memory while the app runs and saved to `data/library.json` as JSON; no external database or third-party package is used.

## Run

From this directory:

```bash
python3 cli.py
```

The app starts with an empty catalogue. Use the menu to add books and register members before searching or borrowing. Search is case-insensitive and exact-match for title, author, ISBN, genre, and availability (`yes`/`no`, `true`/`false`, or `available`/`unavailable`).

## Data structures and operations

- Dictionaries store books by ISBN and members by member ID for direct lookups.
- Per-field hash-map indexes map normalized search values to ISBN sets, so exact searches do not scan the full catalogue.
- A FIFO queue per ISBN manages unavailable-book waitlists. A return automatically checks out the book to the next valid member in the queue.
- A counter tracks completed loans for the most-borrowed report.
- JSON is written through a temporary file and atomic replacement to reduce the chance of a partially written data file.

Borrowing a currently unavailable book automatically adds that member to its waitlist. Each book ISBN represents one lendable copy in this prototype.

## Sample data and performance

Choose **Generate random books and members** from the menu to add a random number of sample records. Enter a maximum count for each type (or press Enter for 100); the generated quantity is selected from 1 through that maximum. Sample ISBNs and member IDs use the `DEMO-` prefix.

Menu options **Delete a book** and **Delete a member** remove records after confirmation. A book on loan or a member with borrowed books cannot be deleted; deleting a waitlisted member removes them from the waitlists.

Run the add-operation benchmark separately:

```bash
python3 performance_test.py
```

It measures adding 10, 100, and 1,000 alternating book/member records using the normal add methods, including JSON persistence. Each size uses a temporary data file and does not change `data/library.json`.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## GitHub version history

This project is connected to [ajjon21/ncllibrarysystem](https://github.com/ajjon21/ncllibrarysystem). To record and publish future changes from this directory:

```bash
git add .
git commit -m "Describe your change"
git push -u origin main
```

After the first push, `git push` is sufficient.
