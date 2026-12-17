# Newcastle College Library Prototype

This is my command line interface based Python terminal app for managing the NCL Librarys system, the books and members are held in memory while the app runs and saved to `data/library.json` as JSON; no external database or third-party package is used.

## Run

From this directory:

```bash
python3 cli.py
```

The app starts with an empty catalogue. Use the menu to add books and register members before searching or borrowing. Search is case-insensitive and exact-match for title, author, ISBN, genre, and availability (`yes`/`no`, `true`/`false`, or `available`/`unavailable`).

## How to use the system

There will be 13 options to choose from, each wioth their own functionalities as to what they do, simply entere the number and any details it asks from you, all data such as books and members are stored in the JSON file, I havce attached a video which demonstrates the system working fully and can also show you what each function does.

## Data structures and operations

- Dictionaries store books by ISBN and members by member ID for direct lookups.
- Per-field hash-map indexes map normalized search values to ISBN sets, so exact searches do not scan the full catalogue.
- A FIFO queue per ISBN manages unavailable-book waitlists. A return automatically checks out the book to the next valid member in the queue.
- A counter tracks completed loans for the most-borrowed report.
- JSON is written through a temporary file and atomic replacement to reduce the chance of a partially written data file.

Borrowing a currently unavailable book automatically adds that member to its waitlist. Each book ISBN represents one lendable copy in this prototype.

## Sample data and performance

Choose **Generate random books and members** from the menu to add a random number of sample book/member records. 
Enter a maximum count for each type (or press Enter for 100); the generated quantity is selected from 1 through that maximum. Sample ISBNs and member IDs use the `DEMO-` prefix.

The menu options **Delete a book** and **Delete a member** remove records after confirmation. For a book on loan or a member with borrowed books they cannot be deleted; deleting a member in the waitlist removes them from the waitlist.

Run the add-operation benchmark separately:

```bash
python3 performance_test.py
```

It measures by adding 10, 100, and 1,000 alternating book/member records using the normal add methods, including JSON persistence. Each size uses a temporary data file and does not change `data/library.json`.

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

And thats it!