# Business Rules

## Delivery
- A delivered order must have a delivery date. Missing dates break delivery-time reporting. Severity: medium.
- Delivery cannot happen before purchase. Severity: high.

## Orders and items
- Every delivered or shipped order must have at least one order item. Severity: high.
- Canceled or unavailable orders may have no items. This is expected, not an error.

## Reviews
- A review_id shared across several orders is allowed (one review for several orders).
- The same review_id on the same order twice is a true duplicate. Severity: medium.

## Products
- Products without a category are excluded from category reports. Fill with 'unknown'. Severity: low.

## Fixes
- Never invent dates or values. Quarantine rows that need human review.
- Never delete data without human approval.

## Products
- Every product must have a category name. Missing categories drop products from category reports and recommendations. Severity: medium.
- Fix by setting the category to 'unknown' after human approval. Never guess a real category.