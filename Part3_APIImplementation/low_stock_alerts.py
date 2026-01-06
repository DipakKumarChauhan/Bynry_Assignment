from flask import jsonify, abort
from datetime import datetime, timedelta
from sqlalchemy import func

@app.route("/api/companies/<int:company_id>/alerts/low-stock", methods=["GET"])
def get_low_stock_alerts(company_id):
    """
    Get low stock alerts for all products in a company's warehouses.
    
    Only returns alerts for products that:
    1. Have stock below the low_stock_threshold
    2. Have had sales in the last 30 days
    
    Returns estimated days until stockout based on average daily sales.
    """

    days_window = 30
    since_date = datetime.utcnow() - timedelta(days=days_window)
    DEFAULT_THRESHOLD = 20

    # Validate company exists
    company = Company.query.get(company_id)
    if not company:
        abort(404, description="Company not found")

    # Fetch all inventory for this company's warehouses
    rows = (
        db.session.query(Inventory, Product, Warehouse)
        .join(Product, Inventory.product_id == Product.id)
        .join(Warehouse, Inventory.warehouse_id == Warehouse.id)
        .filter(Product.company_id == company_id)
        .all()
    )

    if not rows:
        return jsonify({"alerts": [], "total_alerts": 0})

    # Extract IDs for bulk queries
    inventory_ids = [inv.id for inv, _, _ in rows]
    product_ids = [prod.id for _, prod, _ in rows]

    # Bulk load sales data (avoid N+1 query)
    sales_map = dict(
        db.session.query(
            InventoryHistory.inventory_id,
            func.coalesce(func.sum(
                func.case(
                    # If data stores negatives, flip them to positive
                    [(InventoryHistory.change_amount < 0,
                      InventoryHistory.change_amount * -1)],
                    else_=InventoryHistory.change_amount
                )
            ), 0)
        )
        .filter(
            InventoryHistory.inventory_id.in_(inventory_ids),
            InventoryHistory.reason == "sale",
            InventoryHistory.created_at >= since_date
        )
        .group_by(InventoryHistory.inventory_id)
        .all()
    )

    # Bulk load supplier data (avoid N+1 query)
    supplier_rows = (
        db.session.query(
            SupplierProduct.product_id,
            Supplier.id,
            Supplier.name,
            Supplier.contact_info
        )
        .join(Supplier, Supplier.id == SupplierProduct.supplier_id)
        .filter(SupplierProduct.product_id.in_(product_ids))
        .all()
    )

    # Map suppliers (first supplier wins)
    supplier_map = {}
    for product_id, sid, sname, contact_info in supplier_rows:
        if product_id not in supplier_map:
            supplier_map[product_id] = {
                "id": sid,
                "name": sname,
                "contact_email": contact_info
            }

    # Generate alerts
    alerts = []

    for inv, product, warehouse in rows:
        # Get low stock threshold for product
        threshold = getattr(product, "low_stock_threshold", DEFAULT_THRESHOLD)

        # Skip if stock is not low
        if inv.quantity >= threshold:
            continue

        # Skip if no recent sales activity
        recent_sales = sales_map.get(inv.id, 0)
        if recent_sales <= 0:
            continue

        # Calculate days until stockout
        avg_daily_sales = recent_sales / days_window if recent_sales else 0
        days_until_stockout = (
            round(inv.quantity / avg_daily_sales, 1)
            if avg_daily_sales > 0 else None
        )

        alerts.append({
            "product_id": product.id,
            "product_name": product.name,
            "sku": product.sku,
            "warehouse_id": warehouse.id,
            "warehouse_name": warehouse.name,
            "current_stock": inv.quantity,
            "threshold": threshold,
            "days_until_stockout": days_until_stockout,
            "supplier": supplier_map.get(product.id)
        })

    return jsonify({
        "alerts": alerts,
        "total_alerts": len(alerts)
    })
