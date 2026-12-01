"""Tests for advancing a tracked credit from the installment payments found in statements."""
from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from decimal import Decimal

from application.services.amortization_service import advance_balance
from application.services.credit_progress_service import compute_progress
from domain.entities.credit import Credit


def make_credit(**overrides: object) -> Credit:
    fields: dict[str, object] = {
        "id": uuid.uuid4(),
        "user_id": uuid.uuid4(),
        "description": "Credito de prueba",
        "cuota_monto": 250000,
        "cuota_numero": 10,
        "cuota_total": 48,
        "created_at": datetime(2026, 1, 15, tzinfo=UTC),
        "saldo_insoluto": None,
        "cuota_numero_as_of": date(2026, 1, 15),
    }
    fields.update(overrides)
    return Credit(**fields)  # type: ignore[arg-type]


class TestComputeProgress:
    def test_counts_only_payments_after_the_baseline_date(self) -> None:
        payments = [date(2025, 12, 10), date(2026, 1, 15), date(2026, 2, 10), date(2026, 3, 10)]
        progress = compute_progress(make_credit(), payments)
        assert progress.cuota_numero == 12
        assert progress.cuotas_detectadas == 2
        assert progress.last_payment_date == date(2026, 3, 10)

    def test_same_payment_uploaded_twice_counts_once(self) -> None:
        payments = [date(2026, 2, 10), date(2026, 2, 10)]
        assert compute_progress(make_credit(), payments).cuota_numero == 11

    def test_never_goes_past_the_last_installment(self) -> None:
        credit = make_credit(cuota_numero=47)
        payments = [date(2026, 2, 10), date(2026, 3, 10), date(2026, 4, 10)]
        progress = compute_progress(credit, payments)
        assert progress.cuota_numero == 48
        assert progress.last_payment_date == date(2026, 2, 10)

    def test_no_payments_leaves_the_credit_unchanged(self) -> None:
        progress = compute_progress(make_credit(saldo_insoluto=Decimal("9000000")), [])
        assert progress.cuota_numero == 10
        assert progress.saldo_insoluto == Decimal("9000000")
        assert progress.last_payment_date is None

    def test_paid_installments_reduce_the_balance(self) -> None:
        credit = make_credit(saldo_insoluto=Decimal("9000000"))
        progress = compute_progress(credit, [date(2026, 2, 10)])
        assert progress.saldo_insoluto is not None
        assert Decimal("9000000") - 250000 < progress.saldo_insoluto < Decimal("9000000")


class TestAdvanceBalance:
    def test_zero_interest_loan_drops_by_the_installment(self) -> None:
        assert advance_balance(Decimal("10000"), Decimal("1000"), 10, 3) == Decimal("7000")

    def test_paying_every_remaining_installment_clears_the_balance(self) -> None:
        assert advance_balance(Decimal("10000"), Decimal("1100"), 10, 10) == Decimal(0)

    def test_no_payments_keeps_the_balance(self) -> None:
        assert advance_balance(Decimal("10000"), Decimal("1100"), 10, 0) == Decimal("10000")
