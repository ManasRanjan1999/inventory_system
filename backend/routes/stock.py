from flask import Blueprint, request, jsonify
from utils.database import db
from models import Product, StockTransaction
from flask_jwt_extended import jwt_required, get_jwt_identity

stock_bp = Blueprint("stock", __name__)

@stock_bp.route("/stock/receive", methods=["POST"])
@jwt_required()
def receive_stock():
    data = request.get_json() or {}
    qty = int(data.get("quantity", 0))
    
    if qty <= 0:
        return jsonify({"msg": "quantity must be > 0"}), 400
    
    product = None
    if data.get("product_id"):
        product = Product.query.get(data["product_id"])
    elif data.get("sku"):
        product = Product.query.filter_by(sku=data["sku"]).first()
    
    if not product:
        return jsonify({"msg": "product not found"}), 404
    
    try:
        # Create a nested transaction/savepoint
        with db.session.begin_nested():
            product.quantity = product.quantity + qty
            
            txn = StockTransaction(
                product_id=product.id,
                txn_type="IN",
                quantity=qty,
                unit_price=data.get("unit_price"),
                note=data.get("note"),
                created_by=get_jwt_identity()
            )
            db.session.add(txn)
        
        # Commit the outer transaction
        db.session.commit()
        
        return jsonify({
            "msg": "received",
            "product": product.to_dict(),
            "transaction": txn.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({"msg": "Error processing stock receipt", "error": str(e)}), 500
@stock_bp.route("/stock/sale", methods=["POST"])
@jwt_required()
def sale_stock():
    data = request.get_json() or {}
    qty = int(data.get("quantity", 0))
    if qty <= 0:
        return jsonify({"msg":"quantity must be > 0"}), 400
    product = None
    if data.get("product_id"):
        product = Product.query.filter_by(id=data["product_id"]).with_for_update().first()
    elif data.get("sku"):
        product = Product.query.filter_by(sku=data["sku"]).with_for_update().first()
    else:
        return jsonify({"msg":"product_id or sku required"}), 400
    if not product:
        return jsonify({"msg":"product not found"}), 404
    if product.quantity < qty:
        return jsonify({"msg":"insufficient stock", "available": product.quantity}), 400
    with db.session.begin_nested():
        product.quantity = product.quantity - qty
        txn = StockTransaction(product_id=product.id, txn_type="OUT", quantity=qty,
                               unit_price=data.get("unit_price"), note=data.get("note"), created_by=get_jwt_identity())
        db.session.add(txn)
        db.session.add(product)
    return jsonify({"msg":"sold", "product": product.to_dict(), "transaction": txn.to_dict()}), 201

@stock_bp.route("/stock/transactions", methods=["GET"])
@jwt_required()
def list_transactions():
    page = int(request.args.get("page", 1))
    per = int(request.args.get("per_page", 50))
    q = StockTransaction.query.order_by(StockTransaction.created_at.desc()).paginate(page=page, per_page=per, error_out=False)
    return jsonify({"items":[t.to_dict() for t in q.items], "total": q.total, "page": q.page, "per_page": q.per_page}), 200

@stock_bp.route("/stock/levels", methods=["GET"])
@jwt_required()
def inventory_levels():
    products = Product.query.order_by(Product.name).all()
    return jsonify([{"id": p.id, "sku": p.sku, "name": p.name, "quantity": p.quantity} for p in products]), 200

