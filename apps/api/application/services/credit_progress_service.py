from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from application.services.amortization_service import advance_balance
from domain.entities.credit import Credit


@dataclass
class CreditProgress:
    cuota_numero: int
    saldo_insoluto: Decimal | None
    # Payments found in uploaded statements after the credit's baseline date
    cuotas_detectadas: int
    last_payment_date: date | None


def compute_progress(credit: Credit, payment_dates: list[date]) -> CreditProgress:
    """Advance a credit past its stored baseline using the installment payments found
    in the user's statements. Payments are counted once per date, so re-uploading the
    same statement never double-counts."""
    as_of = credit.cuota_numero_as_of
    counted = sorted({d for d in payment_dates if as_of is None or d > as_of})
    remaining = max(0, credit.cuota_total - credit.cuota_numero)
    counted = counted[:remaining]
    paid = len(counted)

    saldo = credit.saldo_insoluto
    if saldo is not None and paid:
        saldo = advance_balance(saldo, Decimal(credit.cuota_monto), remaining, paid)

    return CreditProgress(
        cuota_numero=credit.cuota_numero + paid,
        saldo_insoluto=saldo,
        cuotas_detectadas=paid,
        last_payment_date=counted[-1] if counted else None,
    )
