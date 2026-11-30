from decimal import Decimal, InvalidOperation


class InsufficientFundsError(Exception):
    pass


def _to_decimal(value, name):
    """Convert a number to Decimal; reject bools, NaN/inf and non-numbers."""
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal, str)):
        raise TypeError(f"{name} must be a number")
    try:
        d = Decimal(str(value))
    except InvalidOperation:
        raise TypeError(f"{name} must be a number") from None
    if not d.is_finite():
        raise ValueError(f"{name} must be a finite number")
    return d


def validate_transfer(amount, balance):
    amount = _to_decimal(amount, "amount")
    balance = _to_decimal(balance, "balance")
    if amount <= 0:
        raise ValueError("Transfer amount must be greater than zero")
    if amount > balance:
        raise InsufficientFundsError(f"Cannot transfer {amount}: balance is {balance}")
    return True


def calculate_bill_total(amount, fee=0.0):
    """Return amount + fee, exact to the cent (Decimal avoids 0.1 + 0.2 float errors)."""
    amount = _to_decimal(amount, "amount")
    fee = _to_decimal(fee, "fee")
    if amount <= 0:
        raise ValueError("Bill amount must be positive")
    if fee < 0:
        raise ValueError("Fee cannot be negative")
    return (amount + fee).quantize(Decimal("0.01"))


def process_transfer(repo, from_id, to_id, amount):
    """Validate and perform a transfer through a repository object.

    `repo` needs get_balance(account_id) and move(from_id, to_id, amount);
    it is injected so unit tests can mock it.
    """
    if from_id == to_id:
        raise ValueError("Source and destination accounts must differ")
    validate_transfer(amount, repo.get_balance(from_id))
    repo.move(from_id, to_id, amount)
    return True
