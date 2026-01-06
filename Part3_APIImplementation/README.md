# Part 3: API Implementation

## Overview
Low Stock Alert API endpoint that identifies products at risk of stockout across all warehouses for a company.

## Endpoint Specification

**GET** `/api/companies/<int:company_id>/alerts/low-stock`

Returns products with low stock levels and sales activity in the last 30 days.

## Implementation Details

See `low_stock_alerts.py` for complete implementation.

## Key Features

### Smart Alert Logic
- ✅ Only alerts on products with stock below threshold AND recent sales
- ✅ Calculates days until stockout based on average daily sales
- ✅ Returns supplier information for quick ordering

### Performance Optimization
- ✅ Bulk loading of supplier data (avoids N+1 queries)
- ✅ Bulk loading of sales history in one query
- ✅ Joined query for inventory, products, and warehouses
- ✅ Indexed columns for fast lookups

### Configurable Parameters
```python
DEFAULT_THRESHOLD = 20        # Low stock threshold (units)
days_window = 30              # Sales tracking window (days)
```

## Request & Response

### Request
```
GET /api/companies/1/alerts/low-stock
```

### Success Response (200)
```json
{
  "alerts": [
    {
      "product_id": 5,
      "product_name": "Widget Pro",
      "sku": "WID-PRO-001",
      "warehouse_id": 2,
      "warehouse_name": "Warehouse B",
      "current_stock": 15,
      "threshold": 20,
      "days_until_stockout": 7.5,
      "supplier": {
        "id": 3,
        "name": "Acme Supplies",
        "contact_email": "supplier@acme.com"
      }
    }
  ],
  "total_alerts": 1
}
```

### Error Response (404)
```json
{
  "error": "Company not found"
}
```

## Algorithm Explanation

1. **Validate Company**: Check if company exists in database
2. **Fetch Inventory**: Get all products and their inventory across all warehouses
3. **Load Sales History**: Aggregate sales data for last 30 days in bulk
4. **Load Suppliers**: Get primary supplier for each product
5. **Generate Alerts**: For each inventory record:
   - Skip if stock >= threshold
   - Skip if no recent sales
   - Calculate average daily sales rate
   - Calculate days until stockout
   - Include supplier contact for procurement

## Assumptions

1. Low stock threshold: **20 units** (configurable per product)
2. Sales tracking window: **30 days**
3. Alert uses **first linked supplier** for a product
4. Negative values in history are flipped to positive for sales calculation

## Performance Characteristics

- **Time Complexity**: O(n) where n = number of product-warehouse combinations
- **Database Queries**: 4 total (company lookup + inventory join + sales aggregation + supplier lookup)
- **N+1 Query Prevention**: ✅ All data loaded in bulk queries

## Future Enhancements

- Add pagination for large alert lists
- Add filtering by warehouse
- Add critical stock alerts (threshold = 5)
- Add predictive reordering based on demand trends
- Add email notifications to suppliers
