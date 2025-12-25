from flask import Blueprint, request, jsonify
from utils.database import db
from models import Product
from flask_jwt_extended import jwt_required

prod_bp = Blueprint("products", __name__)

@prod_bp.route("/products", methods=["GET"])
@jwt_required()
def list_products():
    qstr = request.args.get("q")
    page = int(request.args.get("page", 1))
    per = int(request.args.get("per_page", 50))
    q = Product.query
    if qstr:
        q = q.filter(Product.name.ilike(f"%{qstr}%") | Product.sku.ilike(f"%{qstr}%"))
    pag = q.order_by(Product.id.desc()).paginate(page=page, per_page=per, error_out=False)
    return jsonify({"items":[p.to_dict() for p in pag.items], "total": pag.total, "page": pag.page, "per_page": pag.per_page})

@prod_bp.route("/products", methods=["POST"])
@jwt_required()
def create_product():
    data = request.get_json() or {}
    sku = data.get("sku")
    name = data.get("name")
    if not sku or not name:
        return jsonify({"msg":"sku and name required"}), 400
    if Product.query.filter_by(sku=sku).first():
        return jsonify({"msg":"sku exists"}), 400
    p = Product(sku=sku, name=name, description=data.get("description"), unit_price=data.get("unit_price", 0.00), quantity=int(data.get("quantity",0)))
    db.session.add(p)
    db.session.commit()
    return jsonify(p.to_dict()), 201

@prod_bp.route("/products/<int:id>", methods=["GET"])
@jwt_required()
def get_product(id):
    p = Product.query.get_or_404(id)
    return jsonify(p.to_dict()), 200

@prod_bp.route("/products/<int:id>", methods=["PUT"])
@jwt_required()
def update_product(id):
    p = Product.query.get_or_404(id)
    data = request.get_json() or {}
    p.sku = data.get("sku", p.sku)
    p.name = data.get("name", p.name)
    p.description = data.get("description", p.description)
    if data.get("unit_price") is not None:
        p.unit_price = data.get("unit_price")
    if data.get("quantity") is not None:
        p.quantity = int(data.get("quantity"))
    db.session.commit()
    return jsonify(p.to_dict()), 200

@prod_bp.route("/products/<int:id>", methods=["DELETE"])
@jwt_required()
def delete_product(id):
    p = Product.query.get_or_404(id)
    db.session.delete(p)
    db.session.commit()
    return jsonify({"msg":"deleted"}), 200

