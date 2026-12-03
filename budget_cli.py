"""Text-based (command line) interface for the Personal Budget Tracker."""

from datetime import date as _date
import budget_logic as logic

MENU = """
==============================================
          PERSONAL BUDGET TRACKER
==============================================
1. Add Transaction
2. View All Transactions
3. Search Transactions
4. Sort Transactions
5. Edit Transaction
6. Delete Transaction
7. View Summary
8. Save Data
9. Exit
"""


def display_menu():
    """Print the main menu."""
    print(MENU)


def print_table(transactions, title="Transactions"):
    """Print a list of transactions as a formatted table."""
    print(f"\n--- {title} ---")
    if not transactions:
        print("No transactions to display.")
        return
    header = (f"{'ID':<4} {'Date':<12} {'Type':<8} {'Category':<16} "
              f"{'Description':<26} {'Amount':>12}")
    print(header)
    print("-" * len(header))
    for record in transactions:
        print(f"{record.get('id', ''):<4} "
              f"{str(record.get('date', '')):<12} "
              f"{str(record.get('type', '')):<8} "
              f"{str(record.get('category', ''))[:16]:<16} "
              f"{str(record.get('description', ''))[:26]:<26} "
              f"{logic.format_currency(record.get('amount', 0)):>12}")


def _prompt_id(transactions):
    """Ask for a transaction id and return the matching record (or None)."""
    raw = input("Transaction ID: ").strip()
    record = logic.find_transaction(transactions, raw)
    if record is None:
        print(f"Error: no transaction found with ID {raw}.")
    return record


def add_transaction_flow(transactions):
    """Prompt for details and add a new transaction."""
    print("\n--- Add Transaction ---")
    type_ = input("Type (income/expense): ").strip()
    amount = input("Amount: ").strip()
    category = input("Category: ").strip()
    description = input("Description: ").strip()
    date_str = input(f"Date (YYYY-MM-DD) [{_date.today().isoformat()}]: ").strip()
    if not date_str:
        date_str = _date.today().isoformat()

    is_valid, error = logic.validate_transaction(type_, amount, category, description, date_str)
    if not is_valid:
        print(f"Error: {error}")
        return

    record = logic.add_transaction(transactions, {
        "type": type_, "amount": amount, "category": category,
        "description": description, "date": date_str,
    })
    logic.save_transactions(transactions)
    print(f"Transaction added with ID {record['id']}.")


def view_transactions(transactions):
    """Display every transaction."""
    print_table(transactions, "All Transactions")


def search_flow(transactions):
    """Search transactions by category, description or any field."""
    print("\n--- Search Transactions ---")
    term = input("Search term: ").strip()
    print("Search field: 1) category  2) description  3) all fields")
    choice = input("Choice [1]: ").strip() or "1"
    field = {"1": "category", "2": "description", "3": "all"}.get(choice, "category")
    results = logic.search_transactions(transactions, term, field)
    print_table(results, f"Search results for '{term}' ({len(results)} found)")


def sort_flow(transactions):
    """Display transactions sorted by a chosen field."""
    print("\n--- Sort Transactions ---")
    print("Sort by: 1) date  2) amount  3) category")
    choice = input("Choice [1]: ").strip() or "1"
    field = {"1": "date", "2": "amount", "3": "category"}.get(choice, "date")
    order = input("Order (a)scending / (d)escending [a]: ").strip().lower()
    reverse = order.startswith("d")
    print_table(logic.sort_transactions(transactions, field, reverse),
                f"Sorted by {field} ({'descending' if reverse else 'ascending'})")


def edit_flow(transactions):
    """Edit an existing transaction (blank input keeps the old value)."""
    print("\n--- Edit Transaction ---")
    record = _prompt_id(transactions)
    if record is None:
        return

    print_table([record], f"Editing transaction {record['id']}")
    print("Press Enter to keep the current value.")
    type_ = input(f"Type [{record['type']}]: ").strip() or record["type"]
    amount = input(f"Amount [{record['amount']}]: ").strip() or str(record["amount"])
    category = input(f"Category [{record['category']}]: ").strip() or record["category"]
    description = input(f"Description [{record['description']}]: ").strip() or record["description"]
    date_str = input(f"Date [{record['date']}]: ").strip() or record["date"]

    is_valid, error = logic.validate_transaction(type_, amount, category, description, date_str)
    if not is_valid:
        print(f"Error: {error}")
        return

    logic.edit_transaction(transactions, record["id"], {
        "type": type_, "amount": amount, "category": category,
        "description": description, "date": date_str,
    })
    logic.save_transactions(transactions)
    print("Transaction updated successfully.")


def delete_flow(transactions):
    """Delete a transaction after confirmation."""
    print("\n--- Delete Transaction ---")
    record = _prompt_id(transactions)
    if record is None:
        return
    print_table([record], f"Transaction {record['id']}")
    if input("Delete this transaction? (y/N): ").strip().lower() != "y":
        print("Deletion cancelled.")
        return
    logic.delete_transaction(transactions, record["id"])
    logic.save_transactions(transactions)
    print("Transaction deleted.")


def summary_flow(transactions):
    """Display income, expenses, balance and spending by category."""
    income, expenses, balance, categories = logic.calculate_summary(transactions)
    print("\n--- Financial Summary ---")
    print(f"Total income   : {logic.format_currency(income)}")
    print(f"Total expenses : {logic.format_currency(expenses)}")
    print(f"Balance        : {logic.format_currency(balance)}")
    print("\nSpending by category:")
    if not categories:
        print("  (no expenses recorded)")
    else:
        for name, total in sorted(categories.items(), key=lambda kv: kv[1], reverse=True):
            print(f"  {name:<20} {logic.format_currency(total):>12}")


def main():
    """Run the text-based budget tracker application."""
    transactions = logic.load_transactions()
    print(f"Loaded {len(transactions)} transaction(s) from {logic.DEFAULT_FILE}.")

    while True:
        display_menu()
        try:
            choice = input("Enter your choice (1-9): ").strip()

            if choice == "1":
                add_transaction_flow(transactions)
            elif choice == "2":
                view_transactions(transactions)
            elif choice == "3":
                search_flow(transactions)
            elif choice == "4":
                sort_flow(transactions)
            elif choice == "5":
                edit_flow(transactions)
            elif choice == "6":
                delete_flow(transactions)
            elif choice == "7":
                summary_flow(transactions)
            elif choice == "8":
                if logic.save_transactions(transactions):
                    print("Data saved successfully.")
                else:
                    print("Error: could not save data.")
            elif choice == "9":
                logic.save_transactions(transactions)
                print("Goodbye.")
                break
            else:
                print("Invalid choice. Please enter 1-9.")
        except (EOFError, KeyboardInterrupt):
            print("\nSaving and exiting.")
            logic.save_transactions(transactions)
            break


if __name__ == "__main__":
    main()