# Data Dictionary

## orders
One row per order. order_id is the primary key.
- customer_id: links to customers.customer_id. Each order gets its own customer_id.
- order_status: one of created, approved, invoiced, processing, shipped, delivered, canceled, unavailable.
- order_purchase_timestamp: when the customer placed the order.
- order_approved_at: when payment was approved. Can be empty if the order was canceled before approval.
- order_delivered_customer_date: when the customer received the order. Should be filled for delivered orders.

## order_items
One row per item in an order. An order with 3 items has 3 rows.
- price: item price in BRL. Must be greater than 0.
- freight_value: shipping cost for the item.

## order_reviews
Customer reviews after delivery.
- review_id: id of the review form. The same review_id can appear on more than one order when a customer reviews several orders at once.
- review_score: 1 to 5.

## products
- product_category_name: category in Portuguese. 'unknown' means the category was missing at source.