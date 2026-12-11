# FoodWise AI — Database overview

The local SQLite database is created automatically by `frontend/app.py`.

## Tables

- `products`: groceries currently tracked in the household kitchen, including category, quantity, unit, price and expiry date.
- `consumption`: weekly amount consumed for each product. This is the history used by Linear Regression.
- `shopping_items`: manual and AI-generated shopping list entries.
- `recipes`: locally stored recipe ideas and their ingredient lists.

`consumption.product_id` references `products.id`. Deleting a product also deletes its consumption history.
