from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.models import InventoryMovement, Product

TYPE_LABELS = {"SALE": "Venda"}


def type_label(movement_type: str) -> str:
    return TYPE_LABELS.get(movement_type, movement_type)


def list_movements(session: Session, product_id: int | None = None) -> list[InventoryMovement]:
    query = (
        select(InventoryMovement)
        .options(joinedload(InventoryMovement.product))
        .order_by(InventoryMovement.created_at.desc(), InventoryMovement.id.desc())
    )
    if product_id is not None:
        query = query.where(InventoryMovement.product_id == product_id)
    return list(session.scalars(query))


def list_products_with_movements(session: Session) -> list[Product]:
    return list(
        session.scalars(
            select(Product)
            .where(Product.id.in_(select(InventoryMovement.product_id)))
            .order_by(Product.name, Product.id)
        )
    )
