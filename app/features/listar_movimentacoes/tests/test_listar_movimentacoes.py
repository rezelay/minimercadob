from datetime import datetime

import pytest
from sqlalchemy import delete

from app.core import create_app
from app.core.database import init_database, session_scope
from app.core.models import InventoryMovement, Product
from app.features.listar_movimentacoes.service import (
    list_movements,
    list_products_with_movements,
    type_label,
)


@pytest.fixture(autouse=True)
def clean_movements():
    init_database()
    with session_scope() as db:
        db.execute(delete(InventoryMovement))
    yield
    with session_scope() as db:
        db.execute(delete(InventoryMovement))
        db.execute(delete(Product).where(Product.name.like("Teste Movimentacao%")))


@pytest.fixture
def client():
    return create_app().test_client()


def _create_movement(product_name: str, quantity: int, created_at: datetime) -> int:
    with session_scope() as db:
        product = Product(
            name=product_name,
            description="Produto de teste",
            category="Teste",
            price=1.0,
            stock=10,
        )
        db.add(product)
        db.flush()
        db.add(
            InventoryMovement(
                product_id=product.id,
                type="SALE",
                quantity=quantity,
                created_at=created_at,
            )
        )
        return product.id


def test_list_movements_empty():
    with session_scope() as db:
        assert list_movements(db) == []


def test_list_movements_orders_most_recent_first():
    _create_movement("Teste Movimentacao Antiga", 1, datetime(2026, 1, 1, 10, 0))
    _create_movement("Teste Movimentacao Recente", 2, datetime(2026, 2, 1, 10, 0))

    with session_scope() as db:
        names = [movement.product.name for movement in list_movements(db)]

    assert names == ["Teste Movimentacao Recente", "Teste Movimentacao Antiga"]


def test_type_label_translates_sale():
    assert type_label("SALE") == "Venda"


def test_type_label_keeps_unknown_type():
    assert type_label("ADJUSTMENT") == "ADJUSTMENT"


def test_page_renders_empty_state(client):
    response = client.get("/listar-movimentacoes")

    assert response.status_code == 200
    assert "Nenhuma movimentação registrada ainda.".encode() in response.data


def test_page_lists_product_type_quantity_date(client):
    _create_movement("Teste Movimentacao Arroz", 7, datetime(2026, 3, 15, 14, 30))

    response = client.get("/listar-movimentacoes")
    html = response.data.decode()

    assert response.status_code == 200
    assert "Teste Movimentacao Arroz" in html
    assert "Venda" in html
    assert "<td>7</td>" in html
    assert "15/03/2026 14:30" in html
    assert "Nenhuma movimentação" not in html


def test_api_returns_movements_in_order(client):
    _create_movement("Teste Movimentacao Antiga", 1, datetime(2026, 1, 1, 10, 0))
    _create_movement("Teste Movimentacao Recente", 2, datetime(2026, 2, 1, 10, 0))

    response = client.get("/listar-movimentacoes/api")
    data = response.get_json()

    assert response.status_code == 200
    assert [item["product"] for item in data] == [
        "Teste Movimentacao Recente",
        "Teste Movimentacao Antiga",
    ]
    assert data[0]["type_label"] == "Venda"
    assert data[0]["quantity"] == 2


def test_list_movements_filters_by_product():
    arroz_id = _create_movement("Teste Movimentacao Arroz", 1, datetime(2026, 1, 1, 10, 0))
    _create_movement("Teste Movimentacao Feijao", 2, datetime(2026, 2, 1, 10, 0))

    with session_scope() as db:
        names = [movement.product.name for movement in list_movements(db, arroz_id)]

    assert names == ["Teste Movimentacao Arroz"]


def test_list_movements_without_filter_returns_all():
    _create_movement("Teste Movimentacao Arroz", 1, datetime(2026, 1, 1, 10, 0))
    _create_movement("Teste Movimentacao Feijao", 2, datetime(2026, 2, 1, 10, 0))

    with session_scope() as db:
        assert len(list_movements(db, None)) == 2


def test_list_products_with_movements_only_lists_products_with_movements():
    _create_movement("Teste Movimentacao Feijao", 1, datetime(2026, 1, 1, 10, 0))
    _create_movement("Teste Movimentacao Arroz", 2, datetime(2026, 2, 1, 10, 0))
    with session_scope() as db:
        db.add(
            Product(
                name="Teste Movimentacao Sem Movimento",
                description="Produto de teste",
                category="Teste",
                price=1.0,
                stock=10,
            )
        )

    with session_scope() as db:
        names = [product.name for product in list_products_with_movements(db)]

    assert names == ["Teste Movimentacao Arroz", "Teste Movimentacao Feijao"]


def test_page_shows_product_filter_options(client):
    arroz_id = _create_movement("Teste Movimentacao Arroz", 1, datetime(2026, 1, 1, 10, 0))

    html = client.get("/listar-movimentacoes").data.decode()

    assert 'name="produto"' in html
    assert '<option value="">Todos os produtos</option>' in html
    assert f'<option value="{arroz_id}"' in html


def test_page_filters_by_selected_product(client):
    arroz_id = _create_movement("Teste Movimentacao Arroz", 1, datetime(2026, 1, 1, 10, 0))
    _create_movement("Teste Movimentacao Feijao", 2, datetime(2026, 2, 1, 10, 0))

    response = client.get(f"/listar-movimentacoes?produto={arroz_id}")
    html = response.data.decode()

    assert response.status_code == 200
    assert "<td>Teste Movimentacao Arroz</td>" in html
    assert "<td>Teste Movimentacao Feijao</td>" not in html
    assert f'<option value="{arroz_id}" selected>' in html


def test_page_with_empty_filter_shows_all_movements(client):
    _create_movement("Teste Movimentacao Arroz", 1, datetime(2026, 1, 1, 10, 0))
    _create_movement("Teste Movimentacao Feijao", 2, datetime(2026, 2, 1, 10, 0))

    html = client.get("/listar-movimentacoes?produto=").data.decode()

    assert "<td>Teste Movimentacao Arroz</td>" in html
    assert "<td>Teste Movimentacao Feijao</td>" in html


def test_page_shows_empty_state_for_product_without_movements(client):
    _create_movement("Teste Movimentacao Arroz", 1, datetime(2026, 1, 1, 10, 0))

    html = client.get("/listar-movimentacoes?produto=999999").data.decode()

    assert "Nenhuma movimentação para o produto selecionado." in html
    assert "<td>Teste Movimentacao Arroz</td>" not in html


def test_api_filters_by_product(client):
    arroz_id = _create_movement("Teste Movimentacao Arroz", 1, datetime(2026, 1, 1, 10, 0))
    _create_movement("Teste Movimentacao Feijao", 2, datetime(2026, 2, 1, 10, 0))

    data = client.get(f"/listar-movimentacoes/api?produto={arroz_id}").get_json()

    assert [item["product"] for item in data] == ["Teste Movimentacao Arroz"]
