from flask import request, jsonify, abort
from werkzeug.exceptions import HTTPException
from decimal import Decimal, InvalidOperation
from sqlalchemy.exc import IntegrityError

@app.errorhandler(HTTPException)
def handle_http_exception(e):
    return jsonify({
        "error": {
            "message": e.description,
            "status": e.code
        }
    }), e.code


@app.route('/api/products', methods=['POST'])
def create_product():
    data = request.json or {}

    # Validate required fields
    required = ["name", "sku", "price"]
    missing = [f for f in required if f not in data]
    if missing:
        abort(400, description=f"Missing fields: {', '.join(missing)}")

    # Normalize and validate SKU
    sku = data["sku"].strip().upper()

    # Validate and convert price
    try:
        price = Decimal(str(data["price"]))
        if price < 0:
            abort(400, description="Price cannot be negative")
    except (InvalidOperation, ValueError, TypeError):
        abort(400, description="Invalid price format")

    warehouse_id = data.get("warehouse_id")
    initial_quantity = data.get("initial_quantity", 0)

    # Validate quantity
    try:
        initial_quantity = int(initial_quantity)
        if initial_quantity < 0:
            abort(400, description="Quantity cannot be negative")
    except (ValueError, TypeError):
        abort(400, description="Invalid quantity format")

    try:
        # Create product and add to session
        product = Product(
            name=data["name"],
            sku=sku,
            price=price,
            description=data.get("description")
        )

        db.session.add(product)
        db.session.flush()  # Get product ID without committing

        # Add inventory if warehouse_id provided
        if warehouse_id is not None:
            inv = Inventory(
                product_id=product.id,
                warehouse_id=warehouse_id,
                quantity=initial_quantity
            )
            db.session.add(inv)

        # Single commit - all or nothing
        db.session.commit()

        # Build response
        response = {
            "message": "Product created successfully",
            "product_id": product.id,
            "sku": product.sku
        }

        if warehouse_id is not None:
            response.update({
                "warehouse_id": warehouse_id,
                "initial_quantity": initial_quantity
            })

        return jsonify(response), 201

    except IntegrityError as e:
        db.session.rollback()
        msg = str(e.orig).lower()

        if "sku" in msg or "unique" in msg:
            abort(409, description="SKU already exists")

        if "product_id" in msg and "warehouse_id" in msg:
            abort(409, description="Inventory already exists for this warehouse")

        abort(500, description="Database constraint violation")

    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Unexpected error: {e}", exc_info=True)
        abort(500, description="Failed to create product")
