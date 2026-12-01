# Security review — HostelMate

Review date: 2026-12-01  
Scope: static review of the repository's Django settings, authentication, resident/Warden views, payment flow, reports, notifications, and model constraints. This is not a live penetration test.

## Findings and corrections

| Severity | Finding | Correction in this branch |
|---|---|---|
| Critical | Django SECRET_KEY and PostgreSQL password were hard-coded in settings and committed. | Settings now read values from environment variables; added `.env.example`. **Rotate both credentials.** |
| High | Debug and production security settings were hard-coded. | DEBUG defaults to false; hosts, CSRF origins, secure cookies, HTTPS redirect and HSTS are configurable. |
| High | Custom login had no application login throttling. | Added django-axes, five failed attempts per username/IP pair, 15-minute cool-off. |
| Medium | Residents could submit a different category in profile edit, affecting category-controlled features. | Category is now staff-managed in the edit view and read-only in the profile UI. |
| Medium | Report CSV values could be interpreted as spreadsheet formulas. | Formula-leading cells are escaped before CSV export. |
| Medium | Notification open marked read through GET and redirected to a stored destination without validation. | Open action now requires POST/CSRF and only redirects to a same-host safe URL. |
| Medium | Concurrent or repeated payment-order requests could create multiple unpaid gateway orders for one fee. | Lock fee during order creation, reuse pending order, and enforce one CREATED order per fee with a cleanup migration. |
| Medium | Manual payments could reuse a transaction reference or conflict with a pending online order. | Added transaction-reference and pending-order checks before recording manual payment. |
| Medium | Invalid report filter IDs could trigger server errors. | Validate building/category IDs before building report queries. |
| High (process) | Important access and business rules had no automated regression coverage. | Added security tests and PostgreSQL CI for Django checks, migration consistency, migrations and tests. Dependency vulnerability auditing is included in CI. |

## Required before production

1. Rotate the exposed Django secret and PostgreSQL password. Do not reuse the old values.
2. Because the repository is public, consider removing exposed credentials from Git history after rotation. Coordinate a history rewrite/force-push with anyone using the repository.
3. Create a local ignored `.env` from `.env.example`; set a newly generated `DJANGO_SECRET_KEY` and the correct `DB_PASSWORD`.
4. For production, use HTTPS, `DJANGO_DEBUG=False`, secure cookies, a production host list, HTTPS redirect, and HSTS after verifying the HTTPS deployment.
5. Test the Razorpay flow in test mode and confirm that an abandoned pending order can be resumed. Do not manually mark a fee paid while a pending online order exists.
6. Run `pip-audit -r requirements.txt` and `python manage.py check --deploy` in the actual deployment environment.

## Limits

This review was based on source code and automated regression tests. No live penetration test was performed. GitHub's repository-level secret-scanning and Dependabot alert pages were not available through the connected repository interface; the added CI dependency audit will check the pinned Python packages when the workflow runs.
