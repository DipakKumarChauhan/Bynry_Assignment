# Part 2: Database Design

## Overview
Comprehensive database schema for an inventory management system with support for companies, warehouses, products, suppliers, and bundles.

## Schema Architecture

See `schema.sql` for the complete SQL schema.

## Key Design Decisions

### Multi-Company Support
- **companies** table: Stores company information
- Companies can own multiple warehouses
- Each warehouse belongs to only one company
- Products are company-specific

### Product & Inventory Separation
- **products**: Stores product metadata (name, SKU, description)
- **inventory**: Links products to warehouses with quantities
- Unique constraint on (product_id, warehouse_id) prevents duplicates
- A product can exist in multiple warehouses with different quantities

### Inventory Tracking
- **inventory_history**: Audit trail of all inventory changes
- Tracks change amount, reason (sale, purchase, adjustment), and timestamp
- Enables historical analysis and reconciliation

### Supplier Management
- **suppliers**: Stores supplier information
- **supplier_products**: Many-to-many relationship for supplier-product mapping
- Products can have multiple suppliers

### Product Bundles
- **product_bundles**: Allows products to contain other products
- Bundle quantity indicates how many units of component are in the bundle
- Supports complex product hierarchies

## Database Constraints & Indexes

- ✅ Foreign key constraints for referential integrity
- ✅ Unique constraint on product SKU
- ✅ Unique constraint on (product_id, warehouse_id) in inventory
- ✅ Indexes on frequently queried columns for performance optimization
- ✅ Timestamps on all tables for audit trail

## Design Questions for Clarification

1. Can companies share warehouses or is each warehouse owned by one company only?
2. Is there a warehouse capacity limit to track?
3. Do we need to track reserved stock separately?
4. Should we track which user made changes (user_id in history)?
5. Can bundles contain other bundles (nested bundles)?
6. Do we need authentication and user_id tracking?

## Future Enhancements

- Add user tracking: Store user_id in inventory_history
- Add warehouse capacity: Add capacity column to warehouses table
- Add reserved stock: Add separate reserved_quantity column to inventory
- Add pricing tiers: Create supplier_product_pricing for different supplier prices
