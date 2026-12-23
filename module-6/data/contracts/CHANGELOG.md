# get_repair_quote · contract changelog

## 2.0.0 · preview
Breaking: `line_items[]` (description, amount_eur) replaces `quote_eur`. Consumers pinned to 1.x fail the compatibility test; 2.0.0 ships beside 1.1.0 until they migrate.

## 1.1.0 · production
Adds optional `currency` (default EUR) and `version`. Compatible with every 1.0.0 consumer.

## 1.0.0 · production
`quote_eur` is an integer in EUR; `issued_at` added so freshness can be checked (Part 5).

## 0.9.0 · retired 2026-10-06
`quote_eur` was a formatted string. Retired with zero consumers after a 90-day sunset.
