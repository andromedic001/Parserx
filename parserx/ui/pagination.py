from __future__ import annotations


def display_results_page(results, page_number: int, page_size: int) -> None:
    if not results:
        print("No results to show.")
        return

    start_index = page_number * page_size
    end_index = start_index + page_size
    page_items = results[start_index:end_index]

    if not page_items:
        print("Page does not exist.")
        return

    total_pages = (len(results) + page_size - 1) // page_size

    print(
        f"\nShowing results "
        f"{start_index + 1}-{min(end_index, len(results))} "
        f"of {len(results)}"
    )

    for item in page_items:
        print(f"\nEmail: {item.get('email', '')}")
        print(f"Sender: {item.get('sender', '')}")
        print(f"Subject: {item.get('subject', '')}")
        print(f"Date: {item.get('date', '')}")

    print(f"\nPage {page_number + 1}/{total_pages}")

    if page_number < total_pages - 1:
        print("Use /next for the next page.")

    if page_number > 0:
        print("Use /prev for the previous page.")
