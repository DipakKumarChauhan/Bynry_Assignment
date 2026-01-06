Name - Dipak Kumar Chauhan
Email: dipakofficialcse@gmail.com


Part 1: Code Review & Debugging

Issues in the Code ->
Issue in Input data handling ->
Here one should check whether the data that is being received is correct or not.
And whether the data file received as input contains all the fields or not. 
Optional and required fields are not separated, the code does not even check if required fields are there or not (as database schema is not there and even if known one must implement checks).
SKU uniqueness is not checked. One Should Check if the SKU value in the payload is already present or not, if not present then he must store a new one or else must return that SKU already exists.
Just to make sure the price is decimal a check should have been added.


Incorrect way of Storing and updating Product and Inventory in database->  
Here we are storing Warehouse and product in the same Product database mode. Due to this the error that comes is one product can be stored in a single warehouse only, because if the same product (with same product id ) is stored for one warehouse then storing it for the 2nd warehouse might result in a faulty database . So Product database should only have details about the product and later in Inventory one must link warehouse and product with warehouse and product id as a unique pair.
One must also check if the warehouse id exists or not before creating the inventory.

There is No Error handling done ->
One must use try except or try catch block and raise exceptions or errors to check after every major step if the logic is working fine or not
Correct response status must be generated both for success and error, this helps in both debugging and UX.
One Must also do rollback of data added into the db if something fails in between the process. Making Sure the db does not have wrong or half data stored 
Separate Database commits ->
The code commits twice: once we commit to store data in Products and once to store data into Inventory.
This approach has a structural error. In this method if we successfully commit in Products but fail to commit in inventory then there will be a data mismatch. 
To avoid this we should only commit once everything is staged correctly and everything has been verified.  


Corrected Endpoint Code->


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

    required = ["name", "sku", "price"]
    missing = [f for f in required if f not in data]
    if missing:
        abort(400, description=f"Missing fields: {', '.join(missing)}")

    sku = data["sku"].strip().upper()

    try:
        price = Decimal(str(data["price"]))
        if price < 0:
            abort(400, description="Price cannot be negative")
    except (InvalidOperation, ValueError, TypeError):
        abort(400, description="Invalid price format")

    warehouse_id = data.get("warehouse_id")
    initial_quantity = data.get("initial_quantity", 0)

    try:
        initial_quantity = int(initial_quantity)
        if initial_quantity < 0:
            abort(400, description="Quantity cannot be negative")
    except (ValueError, TypeError):
        abort(400, description="Invalid quantity format")

    try:
        product = Product(
            name=data["name"],
            sku=sku,
            price=price,
            description=data.get("description")
        )

        db.session.add(product)
        db.session.flush()

        if warehouse_id is not None:
            inv = Inventory(
                product_id=product.id,
                warehouse_id=warehouse_id,
                quantity=initial_quantity
            )
            db.session.add(inv)

        db.session.commit()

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


Note: One improvement that we can do is create a separate Model for Warehouse storing its id, name, location, any other important detail if needed. This would allow validation of warehouse_id and stronger relational integrity.

Explanation-> 
Here First We define a simple HTTPException handler to handle errors gracefully. The handler catches the errors and converts them to json response so that api’s can easily display and read + use that data.

In the endpoint logic we load the data, run checks if any value is missing or not.
If missing
 Raise an error and abort execution.
Else
Let the logic execute

Then we convert SKU to upper case to avoid storing the same sku just because one was lowercase and other was upper. We also store prices in decimal format, We also check if the price was in the correct format or not.
Similarly we check Initial quantities to verify we are storing the right amount.
Then Inside a Try block we add data to store in the Product database model.
After This we Check if warehouse id is present or not
If present then we add the data to the Inventory database model.

Once Everything is Staged perfectly we commit all the data into the respective database. And Generate required response message
We Also Perform Integrity Error Check and if there is some issue we rollback and remove the staged data. And generate a response stating the reason for the error with this we can clearly avoid storing Wrong or partial data.
At last there is a Normal Exception block that rollback’s the data for any unforeseen error.

Part 2: Database Design 

Database Schema ->

-- Companies
CREATE TABLE companies (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Warehouses (each belongs to a company)
CREATE TABLE warehouses (
    id BIGSERIAL PRIMARY KEY,
    company_id BIGINT NOT NULL REFERENCES companies(id),
    name VARCHAR(255) NOT NULL,
    location TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Products
CREATE TABLE products (
    id BIGSERIAL PRIMARY KEY,
    company_id BIGINT NOT NULL REFERENCES companies(id),
    sku VARCHAR(100) NOT NULL UNIQUE,
    name VARCHAR(255) NOT NULL,
    is_bundle BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Inventory (product in warehouse with quantity)
CREATE TABLE inventory (
    id BIGSERIAL PRIMARY KEY,
    product_id BIGINT NOT NULL REFERENCES products(id),
    warehouse_id BIGINT NOT NULL REFERENCES warehouses(id),
    quantity INT NOT NULL DEFAULT 0,
    UNIQUE (product_id, warehouse_id)
);

-- Inventory history (tracks changes)
CREATE TABLE inventory_history (
    id BIGSERIAL PRIMARY KEY,
    inventory_id BIGINT NOT NULL REFERENCES inventory(id),
    change_amount INT NOT NULL,
    reason VARCHAR(255),
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Suppliers
CREATE TABLE suppliers (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    contact_info TEXT
);

-- Supplier ↔ Product (many to many)
CREATE TABLE supplier_products (
    supplier_id BIGINT NOT NULL REFERENCES suppliers(id),
    product_id BIGINT NOT NULL REFERENCES products(id),
    PRIMARY KEY (supplier_id, product_id)
);

-- Product bundles (bundle contains other products)
CREATE TABLE product_bundles (
    bundle_product_id BIGINT NOT NULL REFERENCES products(id),
    component_product_id BIGINT NOT NULL REFERENCES products(id),
    quantity INT NOT NULL,
    PRIMARY KEY (bundle_product_id, component_product_id)
);

-- Helpful indexes (performance)
CREATE INDEX idx_inventory_product ON inventory(product_id);
CREATE INDEX idx_inventory_warehouse ON inventory(warehouse_id);
CREATE INDEX idx_history_inventory ON inventory_history(inventory_id);
CREATE INDEX idx_supplier_products_product ON supplier_products(product_id);


Question Or Doubts:-
Can companies share Warehouses or a warehouse is owned by one company only.
Is there a warehouse limit that we need to track 
Do we need to track reserved stock too.
I have not applied a logic for tracking User who makes the changes,Is it important
Can Bundles Contain Other Bundles
Do We need to implement authentification and store user_id too.

Explanation


In this schema I created a table for companies because in the first point it mentions “Companies can have multiple warehouses” , a simple table for Products and Warehouses is made.

I have Created a different table for Inventory instead of storing quantity inside the Products, because a product can be in multiple warehouses. I combined Product id and Warehouse id pair and enforced it as unique to avoid any kind of duplicates being stored in Inventory.
A Table to track all the changes in Inventory has also been created.
A table to store supplier details has also been made making it easy and clear to store all the data without chaos.
Extra data tables for managing the requirements of bundles have also been made.
I have made sure that the data is stored, retrieved without any discrepancy.Making data storage modular and robust to adapt to future changes. All the data is stored with timestamps in case future verification is needed

Part 3: API Implementation

Code: 

from flask import jsonify, abort
from datetime import datetime, timedelta
from sqlalchemy import func

@app.route("/api/companies/<int:company_id>/alerts/low-stock", methods=["GET"])
def get_low_stock_alerts(company_id):


    days_window = 30
    since_date = datetime.utcnow() - timedelta(days=days_window)
    DEFAULT_THRESHOLD = 20


    company = Company.query.get(company_id)
    if not company:
        abort(404, description="Company not found")
    rows = (
        db.session.query(Inventory, Product, Warehouse)
        .join(Product, Inventory.product_id == Product.id)
        .join(Warehouse, Inventory.warehouse_id == Warehouse.id)
        .filter(Product.company_id == company_id)
        .all()
    )

    if not rows:
        return jsonify({"alerts": [], "total_alerts": 0})


    inventory_ids = [inv.id for inv, _, _ in rows]
    product_ids = [prod.id for _, prod, _ in rows]

   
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

    supplier_map = {}
    for product_id, sid, sname, contact_info in supplier_rows:
        if product_id not in supplier_map:   # first supplier wins
            supplier_map[product_id] = {
                "id": sid,
                "name": sname,
                "contact_email": contact_info
            }

    alerts = []

    for inv, product, warehouse in rows:

        threshold = getattr(product, "low_stock_threshold", DEFAULT_THRESHOLD)

        # not low stock? skip
        if inv.quantity >= threshold:
            continue

        recent_sales = sales_map.get(inv.id, 0)

        # no recent sales? skip
        if recent_sales <= 0:
            continue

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


Assumptions : 
Low Stock threshold of 20 is being assumed
Recent Sales Activity window is assumed to be 30 days
For Alert I run the first liked Supplier.
I also tried to Avoid N+1 Queries, by bulk loading Suppliers and recent sales.

Explanation: 
This endpoint finds products that are about to run out, across all warehouses for a company.
This endpoint runs a check if the company exists and then fetches all the products with their inventory. I also load recent sales and supplier info in bulk to avoid running one query per product. This helps us avoid N+1 performance problem
Alert for a product is only triggered only if stock is below the threshold and also has sales in the last 30 days.
This end point also calculates how much time it will take to run out of stock using the average sales data.
