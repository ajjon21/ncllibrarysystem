"""Measure the time taken to add library records at several dataset sizes."""

from __future__ import annotations

import tempfile
import time
from pathlib import Path

from library import Book, Library, Member


def benchmark_additions(sizes: tuple[int, ...] = (10, 100, 1000)) -> list[tuple[int, float]]:
    """Measure the time to add alternating book and member records at each size."""
    results = []
    for size in sizes:
        if size < 1:
            raise ValueError("Benchmark sizes must be at least one.")

        with tempfile.TemporaryDirectory() as temp_dir:
            library = Library(Path(temp_dir) / "library.json")
            started = time.perf_counter()
            for index in range(size):
                if index % 2 == 0:
                    library.add_book(
                        Book(
                            title=f"Benchmark Book {index}",
                            author="Benchmark Author",
                            isbn=f"BENCH-{index:06d}",
                            genre="Benchmark",
                        )
                    )
                else:
                    library.add_member(
                        Member(
                            member_id=f"BENCH-{index:06d}",
                            name=f"Benchmark Member {index}",
                            books_borrowed=[],
                        )
                    )
            results.append((size, time.perf_counter() - started))
    return results


def main() -> None:
    """Print benchmark results for all configured dataset sizes."""
    print("Add-operation benchmark (book/member records; persistence included)")
    for size, elapsed in benchmark_additions():
        print(f"{size:>4} records: {elapsed:.3f} seconds")


if __name__ == "__main__":
    main()
