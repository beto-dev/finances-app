"""Tests for ChatWithDataUseCase."""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any
from uuid import UUID

from application.use_cases.chat_with_data import _MAX_CHARGES_LIMIT, _MAX_MONTHS_BACK, ChatWithDataUseCase
from domain.entities.charge import Charge
from domain.repositories.charge_repository import ChargeRepository
from tests.conftest import (
    TEST_FAMILY_ID,
    TEST_USER_ID,
    MockCategoryRepo,
    MockChargeRepo,
    MockUserRepo,
    make_category,
    make_charge,
    make_user,
)


class _SplitChargeRepo(ChargeRepository):
    """Returns different charges for get_personal vs get_by_family, so tests can tell
    whether a tool handler is combining both (real family members are always
    family-scoped, so get_personal alone returns nothing for them)."""

    def __init__(self, personal: list[Charge], family: list[Charge]) -> None:
        self._personal = personal
        self._family = family

    async def get_personal(self, user_id: UUID, month: int | None = None, year: int | None = None) -> list[Charge]:
        return self._personal

    async def get_by_family(
        self, family_id: UUID, month: int | None, year: int | None, uploaded_by_filter: UUID | None = None
    ) -> list[Charge]:
        return self._family

    async def get_by_id(self, charge_id: UUID) -> Charge | None:
        raise NotImplementedError

    async def get_by_statement(self, statement_id: UUID) -> list[Charge]:
        raise NotImplementedError

    async def get_confirmed_by_family(self, family_id: UUID, month: int | None, year: int | None) -> list[Charge]:
        raise NotImplementedError

    async def bulk_create(self, statement_id, charges):
        raise NotImplementedError

    async def update_category(self, charge_id, category_id):
        raise NotImplementedError

    async def update_cuota_numero(self, charge_id, cuota_numero):
        raise NotImplementedError

    async def bulk_confirm(self, charge_ids):
        raise NotImplementedError

    async def bulk_unshare(self, charge_ids):
        raise NotImplementedError

    async def bulk_update_categories(self, charges):
        raise NotImplementedError

    async def delete_by_statement(self, statement_id):
        raise NotImplementedError

    async def delete(self, charge_id):
        raise NotImplementedError

    async def count_similar(self, uploaded_by, pattern, exclude_id, exclude_category_id):
        raise NotImplementedError

    async def apply_category_by_pattern(self, uploaded_by, pattern, category_id, exclude_id):
        raise NotImplementedError

    async def count_similar_unshared(self, uploaded_by, pattern, exclude_id):
        raise NotImplementedError

    async def bulk_share_by_pattern(self, uploaded_by, pattern, exclude_id):
        raise NotImplementedError


@dataclass
class _ToolUseBlock:
    name: str
    input: dict[str, Any]
    id: str = "tool_1"
    type: str = "tool_use"


@dataclass
class _TextBlock:
    text: str
    type: str = "text"


@dataclass
class _FakeResponse:
    content: list[Any]
    stop_reason: str


class _FakeMessages:
    def __init__(self, responses: list[_FakeResponse]) -> None:
        self._responses = list(responses)
        self.calls: list[dict[str, Any]] = []

    async def create(self, **kwargs: Any) -> _FakeResponse:
        self.calls.append(kwargs)
        return self._responses.pop(0)


class _FakeAnthropicClient:
    def __init__(self, responses: list[_FakeResponse]) -> None:
        self.messages = _FakeMessages(responses)


class _AlwaysToolUseClient:
    """Simulates a model that keeps requesting tools forever, to test the round cap."""

    def __init__(self) -> None:
        self.messages = self
        self.call_count = 0

    async def create(self, **kwargs: Any) -> _FakeResponse:
        self.call_count += 1
        block = _ToolUseBlock(
            name="get_monthly_summary", input={"month": 3, "year": 2026}, id=f"t{self.call_count}"
        )
        return _FakeResponse(content=[block], stop_reason="tool_use")


class TestChatWithDataUseCase:
    async def test_direct_text_reply_without_tool_use(self) -> None:
        client = _FakeAnthropicClient(
            [_FakeResponse(content=[_TextBlock(text="Hola, ¿en qué te ayudo?")], stop_reason="end_turn")]
        )
        uc = ChatWithDataUseCase(MockChargeRepo(), MockCategoryRepo(), MockUserRepo(make_user()), client)

        reply = await uc.execute("hola", [], TEST_USER_ID)

        assert reply == "Hola, ¿en qué te ayudo?"

    async def test_resolves_monthly_summary_tool_call(self) -> None:
        family_id = uuid.uuid4()
        cat = make_category(name="Comida")
        charge = make_charge(amount=Decimal("5000"), category_id=cat.id, charge_date=date(2026, 3, 5))
        client = _FakeAnthropicClient(
            [
                _FakeResponse(
                    content=[_ToolUseBlock(name="get_monthly_summary", input={"month": 3, "year": 2026})],
                    stop_reason="tool_use",
                ),
                _FakeResponse(content=[_TextBlock(text="Gastaste $5.000 en marzo.")], stop_reason="end_turn"),
            ]
        )
        uc = ChatWithDataUseCase(
            MockChargeRepo([charge]),
            MockCategoryRepo([cat]),
            MockUserRepo(make_user(family_id=family_id)),
            client,
        )

        reply = await uc.execute("¿cuánto gasté en marzo?", [], TEST_USER_ID)

        assert reply == "Gastaste $5.000 en marzo."
        assert len(client.messages.calls) == 2
        tool_result_message = client.messages.calls[1]["messages"][-1]
        assert tool_result_message["role"] == "user"
        assert "5000" in tool_result_message["content"][0]["content"]

    async def test_stops_after_five_rounds_without_resolution(self) -> None:
        client = _AlwaysToolUseClient()
        uc = ChatWithDataUseCase(MockChargeRepo(), MockCategoryRepo(), MockUserRepo(make_user()), client)

        reply = await uc.execute("dame un resumen", [], TEST_USER_ID)

        assert reply == "No se pudo generar una respuesta."
        assert client.call_count == 5

    async def test_returns_message_when_user_not_found(self) -> None:
        client = _FakeAnthropicClient([])
        uc = ChatWithDataUseCase(MockChargeRepo(), MockCategoryRepo(), MockUserRepo(make_user()), client)

        reply = await uc.execute("hola", [], uuid.uuid4())

        assert reply == "No se pudo obtener la información del usuario."

    async def test_get_charges_filters_by_category_name(self) -> None:
        cat_food = make_category(name="Comida")
        cat_transport = make_category(name="Transporte")
        charge_food = make_charge(description="Restaurante", amount=Decimal("3000"), category_id=cat_food.id)
        charge_transport = make_charge(description="Uber", amount=Decimal("2000"), category_id=cat_transport.id)
        client = _FakeAnthropicClient(
            [
                _FakeResponse(
                    content=[_ToolUseBlock(name="get_charges", input={"category_name": "comida"})],
                    stop_reason="tool_use",
                ),
                _FakeResponse(content=[_TextBlock(text="Solo gastaste en Comida.")], stop_reason="end_turn"),
            ]
        )
        uc = ChatWithDataUseCase(
            MockChargeRepo([charge_food, charge_transport]),
            MockCategoryRepo([cat_food, cat_transport]),
            MockUserRepo(make_user()),
            client,
        )

        reply = await uc.execute("¿qué gasté en comida?", [], TEST_USER_ID)

        assert reply == "Solo gastaste en Comida."
        tool_result_message = client.messages.calls[1]["messages"][-1]
        result_json = tool_result_message["content"][0]["content"]
        assert "Restaurante" in result_json
        assert "Uber" not in result_json

    async def test_get_charges_clamps_limit_regardless_of_model_input(self) -> None:
        charges = [make_charge(amount=Decimal(str(i + 1))) for i in range(_MAX_CHARGES_LIMIT + 10)]
        uc = ChatWithDataUseCase(
            MockChargeRepo(charges), MockCategoryRepo(), MockUserRepo(make_user()), _FakeAnthropicClient([])
        )

        result = await uc._get_charges({"limit": _MAX_CHARGES_LIMIT + 500}, TEST_USER_ID, None, {}, [])

        assert len(result) == _MAX_CHARGES_LIMIT

    async def test_get_trend_clamps_months_back_regardless_of_model_input(self) -> None:
        uc = ChatWithDataUseCase(
            MockChargeRepo(), MockCategoryRepo(), MockUserRepo(make_user()), _FakeAnthropicClient([])
        )

        result = await uc._trend({"months_back": _MAX_MONTHS_BACK + 500}, TEST_USER_ID, None)

        assert len(result) == _MAX_MONTHS_BACK

    async def test_get_charges_includes_family_scoped_charges(self) -> None:
        """Reproduces the 'septiembre 2026 → no encontré registros' bug: a real family
        member's charges all live under get_by_family (get_personal alone is always
        empty for them), so get_charges must combine both or it silently finds nothing."""
        cat = make_category(name="Comida")
        family_charge = make_charge(
            description="Supermercado", amount=Decimal("12000"), category_id=cat.id, charge_date=date(2026, 9, 10)
        )
        repo = _SplitChargeRepo(personal=[], family=[family_charge])
        uc = ChatWithDataUseCase(
            repo, MockCategoryRepo([cat]), MockUserRepo(make_user(family_id=TEST_FAMILY_ID)), _FakeAnthropicClient([])
        )

        result = await uc._get_charges(
            {"month": 9, "year": 2026}, TEST_USER_ID, TEST_FAMILY_ID, {cat.id: cat.name}, [cat]
        )

        assert len(result) == 1
        assert result[0]["description"] == "Supermercado"

    async def test_category_breakdown_includes_family_scoped_charges(self) -> None:
        cat = make_category(name="Comida")
        family_charge = make_charge(amount=Decimal("8000"), category_id=cat.id, charge_date=date(2026, 9, 10))
        repo = _SplitChargeRepo(personal=[], family=[family_charge])
        uc = ChatWithDataUseCase(
            repo, MockCategoryRepo([cat]), MockUserRepo(make_user(family_id=TEST_FAMILY_ID)), _FakeAnthropicClient([])
        )

        result = await uc._category_breakdown(
            {"month": 9, "year": 2026}, TEST_USER_ID, TEST_FAMILY_ID, {cat.id: cat.name}
        )

        assert result == [{"category": "Comida", "expenses": 8000.0, "income": 0.0}]

    async def test_trend_includes_family_scoped_charges(self) -> None:
        family_charge = make_charge(amount=Decimal("5000"), charge_date=date.today())
        repo = _SplitChargeRepo(personal=[], family=[family_charge])
        uc = ChatWithDataUseCase(
            repo, MockCategoryRepo(), MockUserRepo(make_user(family_id=TEST_FAMILY_ID)), _FakeAnthropicClient([])
        )

        result = await uc._trend({"months_back": 1}, TEST_USER_ID, TEST_FAMILY_ID)

        assert result[0]["expenses"] == 5000.0
