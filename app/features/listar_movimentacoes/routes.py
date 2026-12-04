from flask import Blueprint, jsonify, render_template, request

from app.core.database import session_scope
from app.features.listar_movimentacoes.service import (
    list_movements,
    list_products_with_movements,
    type_label,
)

bp = Blueprint(
    "listar_movimentacoes",
    __name__,
    url_prefix="/listar-movimentacoes",
    template_folder="templates",
)


def _selected_product_id() -> int | None:
    return request.args.get("produto", type=int)


@bp.get("")
def page():
    product_id = _selected_product_id()
    with session_scope() as db:
        movements = list_movements(db, product_id)
        products = list_products_with_movements(db)
    return render_template(
        "listar-movimentacoes.html",
        movements=movements,
        products=products,
        selected_product_id=product_id,
        type_label=type_label,
    )


@bp.get("/api")
def api():
    with session_scope() as db:
        movements = list_movements(db, _selected_product_id())
    return jsonify(
        [
            {
                "id": movement.id,
                "product": movement.product.name,
                "type": movement.type,
                "type_label": type_label(movement.type),
                "quantity": movement.quantity,
                "created_at": movement.created_at.isoformat(),
            }
            for movement in movements
        ]
    )
