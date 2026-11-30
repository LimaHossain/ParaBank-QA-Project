from decimal import Decimal
from unittest.mock import Mock

import pytest

from src.banking import (
    InsufficientFundsError,
    calculate_bill_total,
    process_transfer,
    validate_transfer,
)


class TestTransferValidation:
    def test_zero_amount_raises(self):
        with pytest.raises(ValueError, match="greater than zero"):
            validate_transfer(0, 100)

    def test_negative_amount_raises(self):
        with pytest.raises(ValueError, match="greater than zero"):
            validate_transfer(-50, 100)

    def test_amount_exceeds_balance_raises(self):
        with pytest.raises(InsufficientFundsError):
            validate_transfer(500, 100)

    def test_valid_transfer_passes(self):
        assert validate_transfer(50, 100) is True

    # boundaries
    def test_amount_equal_to_balance_passes(self):
        assert validate_transfer(100, 100) is True

    def test_amount_one_cent_over_balance_raises(self):
        with pytest.raises(InsufficientFundsError):
            validate_transfer(100.01, 100)

    def test_smallest_positive_amount_passes(self):
        assert validate_transfer(0.01, 100) is True

    # invalid types
    @pytest.mark.parametrize("bad", ["abc", None, [], True])
    def test_non_numeric_amount_raises_type_error(self, bad):
        with pytest.raises(TypeError):
            validate_transfer(bad, 100)

    @pytest.mark.parametrize("bad", [float("nan"), float("inf")])
    def test_non_finite_amount_raises_value_error(self, bad):
        with pytest.raises(ValueError):
            validate_transfer(bad, 100)


class TestBillCalculation:
    def test_bill_without_fee(self):
        assert calculate_bill_total(200) == 200

    def test_bill_with_fee(self):
        assert calculate_bill_total(200, 5.0) == 205.0

    def test_negative_bill_raises(self):
        with pytest.raises(ValueError, match="positive"):
            calculate_bill_total(-10)

    def test_zero_bill_raises(self):
        with pytest.raises(ValueError, match="positive"):
            calculate_bill_total(0)

    def test_negative_fee_raises(self):
        with pytest.raises(ValueError, match="negative"):
            calculate_bill_total(100, -1)

    def test_zero_fee_is_allowed(self):
        assert calculate_bill_total(100, 0) == 100

    def test_no_floating_point_error(self):
        # plain float arithmetic gives 0.30000000000000004
        assert calculate_bill_total(0.1, 0.2) == Decimal("0.30")


class TestProcessTransfer:
    """Uses a mock repository so the logic is tested in isolation."""

    def _repo(self, balance):
        repo = Mock()
        repo.get_balance.return_value = balance
        return repo

    def test_successful_transfer_moves_money_once(self):
        repo = self._repo(100)
        assert process_transfer(repo, 1, 2, 40) is True
        repo.move.assert_called_once_with(1, 2, 40)

    def test_insufficient_funds_does_not_move_money(self):
        repo = self._repo(10)
        with pytest.raises(InsufficientFundsError):
            process_transfer(repo, 1, 2, 40)
        repo.move.assert_not_called()

    def test_same_account_rejected_before_repo_is_used(self):
        repo = self._repo(100)
        with pytest.raises(ValueError, match="differ"):
            process_transfer(repo, 1, 1, 10)
        repo.get_balance.assert_not_called()
        repo.move.assert_not_called()
