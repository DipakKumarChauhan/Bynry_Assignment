# Part 1: Code Review & Debugging

## Issues in the Code

### Issue in Input Data Handling
- Check whether the data being received is correct
- Verify if the data file contains all required fields
- Required and optional fields are not separated
- SKU uniqueness is not checked - should verify if SKU already exists
- Price validation missing - should check if price is in decimal format

### Incorrect Way of Storing and Updating Product and Inventory in Database
- Product and Warehouse stored in same database model
- Same product can only be stored in a single warehouse
- **Solution**: Store product details in Products table, link warehouse and product in Inventory table with unique (warehouse_id, product_id) pair
- Must verify warehouse_id exists before creating inventory

### Missing Error Handling
- No try-catch/try-except blocks
- No proper response status codes for success/error
- No database rollback on failure
- Causes incorrect or half-data in database

### Separate Database Commits Issue
- Code commits twice: once for Products, once for Inventory
- Risk: Success in Products but failure in Inventory creates data mismatch
- **Solution**: Single commit only after everything is staged and verified

## Corrected Implementation

See `corrected_endpoint.py` for the complete corrected Flask endpoint implementation.

## Key Improvements Made

1. ✅ HTTP error handler for graceful error responses
2. ✅ Required field validation
3. ✅ Input format validation (price as Decimal, quantity as int)
4. ✅ Single database transaction (flush then commit)
5. ✅ Integrity error handling with rollback
6. ✅ Proper HTTP status codes (201 for success, 400/409/500 for errors)

## Recommendation

Create a separate Warehouse model for stronger relational integrity and warehouse_id validation.
