from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID


@dataclass
class Credit:
    id: UUID
    user_id: UUID
    description: str
    cuota_monto: int
    cuota_numero: int
    cuota_total: int
    created_at: datetime
    bank: str | None = None
    saldo_insoluto: Decimal | None = None
    # cuota_numero and saldo_insoluto are as of this date; later payments advance them
    cuota_numero_as_of: date | None = None
