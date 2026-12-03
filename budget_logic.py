"""Data handling and calculations for the Personal Budget Tracker."""

import json
import math
import os
from datetime import date
from pathlib import Path
from typing import Any, Iterable, Mapping


DEFAULT_FILE = str(Path(__file__).with_name("transactions.json"))
VALID_TYPES = ("income", "expense")

_SEARCH_FIELDS = {
    "type": ("type",),
    "amount": ("amount",),
    "category": ("category",),
    "description": ("description",),
    "date": ("date",),
    "all": ("id", "type", "amount", "category", "description", "date"),
}
_SORT_FIELDS = ("date", "type", "category", "description", "amount")


def validate_transaction(type_: str, amount: Any, category: str,
                         description: str, date_str: str) -> tuple[bool, str]:
    """Return whether transaction fields are valid and an explanatory error."""
    if not isinstance(type_, str) or type_.strip().lower() not in VALID_TYPES:
        return False, "Type must be income or expense."

    if isinstance(amount, bool):
        return False, "Amount must be a valid number greater than zero."
    try:
        parsed_amount = float(amount)
    except (TypeError, ValueError, OverflowError):
        return False, "Amount must be a valid number greater than zero."
    if not math.isfinite(parsed_amount) or parsed_amount <= 0:
        return False, "Amount must be a valid number greater than zero."

    if not isinstance(category, str) or not category.strip():
        return False, "Category cannot be empty."
    if not isinstance(description, str):
        return False, "Description must be text."
    if not isinstance(date_str, str):
        return False, "Date must use YYYY-MM-DD format."
    try:
        parsed_date = date.fromisoformat(date_str)
    except ValueError:
        return False, "Date must be a valid date in YYYY-MM-DD format."
    if parsed_date.isoformat() != date_str:
        return False, "Date must use YYYY-MM-DD format."

    return True, ""


def _normalise_transaction(transaction: Mapping[str, Any]) -> dict[str, Any]:
    """Validate and normalize transaction fields, excluding its ID."""
    try:
        type_ = transaction["type"]
        amount = transaction["amount"]
        category = transaction["category"]
        description = transaction.get("description", "")
        date_str = transaction["date"]
    except (KeyError, AttributeError) as exc:
        raise ValueError(f"Missing transaction field: {exc}") from exc

    valid, error = validate_transaction(type_, amount, category, description, date_str)
    if not valid:
        raise ValueError(error)

    return {
        "type": type_.strip().lower(),
        "amount": float(amount),
        "category": category.strip(),
        "description": description.strip(),
        "date": date_str,
    }


def _validated_record(record: Mapping[str, Any]) -> dict[str, Any]:
    """Validate a stored record and return its normalized form."""
    if not isinstance(record, Mapping):
        raise ValueError("Each transaction must be an object.")
    identifier = record.get("id")
    if isinstance(identifier, bool) or not isinstance(identifier, int) or identifier < 1:
        raise ValueError("Transaction IDs must be positive integers.")
    return {"id": identifier, **_normalise_transaction(record)}


def load_transactions(filepath: os.PathLike[str] | str = DEFAULT_FILE) -> list[dict[str, Any]]:
    """Load transactions from JSON; a missing file represents an empty budget."""
    path = Path(filepath)
    try:
        with path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except FileNotFoundError:
        return []
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid transaction data in {path}: {exc}") from exc

    if not isinstance(data, list):
        raise ValueError(f"Transaction data in {path} must be a JSON list.")

    transactions = [_validated_record(record) for record in data]
    identifiers = [record["id"] for record in transactions]
    if len(identifiers) != len(set(identifiers)):
        raise ValueError(f"Transaction data in {path} contains duplicate IDs.")
    return transactions


def save_transactions(transactions: Iterable[Mapping[str, Any]],
                      filepath: os.PathLike[str] | str = DEFAULT_FILE) -> bool:
    """Save transactions as JSON, returning False when the file cannot be written."""
    records = [_validated_record(record) for record in transactions]
    identifiers = [record["id"] for record in records]
    if len(identifiers) != len(set(identifiers)):
        raise ValueError("Transactions contain duplicate IDs.")

    path = Path(filepath)
    temporary_path = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.with_name(path.name + ".tmp").open("w", encoding="utf-8") as file:
            temporary_path = Path(file.name)
            json.dump(records, file, indent=2, ensure_ascii=False)
            file.write("\n")
        os.replace(temporary_path, path)
        return True
    except OSError:
        if temporary_path is not None:
            try:
                temporary_path.unlink()
            except OSError:
                pass
        return False


def add_transaction(transactions: list[dict[str, Any]],
                    transaction: Mapping[str, Any]) -> dict[str, Any]:
    """Validate and append a transaction with the next available integer ID."""
    normalized = _normalise_transaction(transaction)
    next_id = max((record["id"] for record in transactions), default=0) + 1
    record = {"id": next_id, **normalized}
    transactions.append(record)
    return record


def find_transaction(transactions: Iterable[dict[str, Any]],
                     identifier: Any) -> dict[str, Any] | None:
    """Find a transaction by its ID, accepting either an integer or text ID."""
    target = str(identifier).strip()
    return next(
        (record for record in transactions if str(record.get("id", "")) == target),
        None,
    )


def edit_transaction(transactions: list[dict[str, Any]], identifier: Any,
                     changes: Mapping[str, Any]) -> dict[str, Any]:
    """Validate and apply field changes to an existing transaction."""
    record = find_transaction(transactions, identifier)
    if record is None:
        raise KeyError(f"No transaction found with ID {identifier}.")
    normalized = _normalise_transaction(changes)
    record.update(normalized)
    return record


def delete_transaction(transactions: list[dict[str, Any]], identifier: Any) -> bool:
    """Remove a transaction by ID and report whether one was found."""
    record = find_transaction(transactions, identifier)
    if record is None:
        return False
    transactions.remove(record)
    return True


def search_transactions(transactions: Iterable[dict[str, Any]], term: str,
                        field: str = "category") -> list[dict[str, Any]]:
    """Return transactions containing the term in the selected field."""
    search_fields = _SEARCH_FIELDS.get(field.lower()) if isinstance(field, str) else None
    if search_fields is None:
        raise ValueError(f"Unsupported search field: {field}")
    needle = str(term).casefold()
    return [
        record for record in transactions
        if any(needle in str(record.get(key, "")).casefold() for key in search_fields)
    ]


def sort_transactions(transactions: Iterable[dict[str, Any]], field: str,
                      reverse: bool = False) -> list[dict[str, Any]]:
    """Return a sorted copy of transactions without changing the source order."""
    if field not in _SORT_FIELDS:
        raise ValueError(f"Unsupported sort field: {field}")
    if field == "amount":
        key = lambda record: float(record.get(field, 0))
    else:
        key = lambda record: str(record.get(field, "")).casefold()
    return sorted(transactions, key=key, reverse=reverse)


def calculate_summary(transactions: Iterable[Mapping[str, Any]]) -> tuple[
        float, float, float, dict[str, float]]:
    """Return income, expenses, balance, and expense totals by category."""
    income_amounts = []
    expense_amounts = []
    category_amounts: dict[str, list[float]] = {}

    for record in transactions:
        amount = float(record.get("amount", 0))
        if record.get("type") == "income":
            income_amounts.append(amount)
        elif record.get("type") == "expense":
            expense_amounts.append(amount)
            category = str(record.get("category", ""))
            category_amounts.setdefault(category, []).append(amount)

    income = math.fsum(income_amounts)
    expenses = math.fsum(expense_amounts)
    categories = {
        category: math.fsum(amounts)
        for category, amounts in category_amounts.items()
    }
    return income, expenses, income - expenses, categories


def format_currency(amount: Any) -> str:
    """Format a numeric amount as US dollars with two decimal places."""
    try:
        value = float(amount)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"Invalid currency amount: {amount!r}") from exc
    if not math.isfinite(value):
        raise ValueError(f"Invalid currency amount: {amount!r}")
    return f"${value:,.2f}"
