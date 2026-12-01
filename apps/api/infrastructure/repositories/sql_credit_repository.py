from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from domain.entities.credit import Credit
from infrastructure.database.models import ChargeModel, CreditModel, StatementModel


def _to_entity(m: CreditModel) -> Credit:
    return Credit(
        id=m.id,
        user_id=m.user_id,
        description=m.description,
        bank=m.bank,
        cuota_monto=m.cuota_monto,
        cuota_numero=m.cuota_numero,
        cuota_total=m.cuota_total,
        saldo_insoluto=m.saldo_insoluto,
        cuota_numero_as_of=m.cuota_numero_as_of,
        created_at=m.created_at,
    )


class SQLCreditRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_user(self, user_id: UUID) -> list[Credit]:
        result = await self._session.execute(
            select(CreditModel)
            .where(CreditModel.user_id == user_id)
            .order_by(CreditModel.created_at.desc())
        )
        return [_to_entity(m) for m in result.scalars().all()]

    async def get_by_id(self, credit_id: UUID) -> Credit | None:
        result = await self._session.execute(
            select(CreditModel).where(CreditModel.id == credit_id)
        )
        m = result.scalar_one_or_none()
        return _to_entity(m) if m else None

    async def create(
        self,
        user_id: UUID,
        description: str,
        bank: str | None,
        cuota_monto: int,
        cuota_numero: int,
        cuota_total: int,
        saldo_insoluto: Decimal | None = None,
    ) -> Credit:
        import uuid as _uuid
        m = CreditModel(
            id=_uuid.uuid4(),
            user_id=user_id,
            description=description,
            bank=bank,
            cuota_monto=cuota_monto,
            cuota_numero=cuota_numero,
            cuota_total=cuota_total,
            saldo_insoluto=saldo_insoluto,
        )
        self._session.add(m)
        await self._session.commit()
        await self._session.refresh(m)
        return _to_entity(m)

    async def update(
        self,
        credit_id: UUID,
        description: str,
        bank: str | None,
        cuota_monto: int,
        cuota_numero: int,
        cuota_total: int,
        saldo_insoluto: Decimal | None = None,
        cuota_numero_as_of: date | None = None,
    ) -> Credit:
        result = await self._session.execute(
            select(CreditModel).where(CreditModel.id == credit_id)
        )
        m = result.scalar_one()
        m.description = description
        m.bank = bank
        m.cuota_monto = cuota_monto
        m.cuota_numero = cuota_numero
        m.cuota_total = cuota_total
        m.saldo_insoluto = saldo_insoluto
        if cuota_numero_as_of is not None:
            m.cuota_numero_as_of = cuota_numero_as_of
        await self._session.commit()
        await self._session.refresh(m)
        return _to_entity(m)

    async def get_payment_dates(self, user_id: UUID, cuota_monto: int) -> list[date]:
        """Dates of the installment payments for a credit in the user's statements:
        charges for exactly the installment amount whose description mentions "cuota"
        (e.g. "Pago Cuota Crédito Consumo N° ...")."""
        result = await self._session.execute(
            select(ChargeModel.date)
            .join(StatementModel, ChargeModel.statement_id == StatementModel.id)
            .where(StatementModel.uploaded_by == user_id)
            .where(ChargeModel.amount == cuota_monto)
            .where(ChargeModel.description.ilike("%cuota%"))
            .distinct()
        )
        return list(result.scalars().all())

    async def delete(self, credit_id: UUID) -> None:
        from sqlalchemy import delete
        await self._session.execute(
            delete(CreditModel).where(CreditModel.id == credit_id)
        )
        await self._session.commit()
