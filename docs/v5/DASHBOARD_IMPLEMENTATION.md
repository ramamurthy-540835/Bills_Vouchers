# GST Easy V5 dashboard implementation

## Release boundary

This document describes V5-only source changes on `stephenv5`. No V4 service, revision, traffic setting, database schema or application source was changed. V5 uses separate web/API identities and V5 task queues while accessing the existing canonical V4 tenant store, as explicitly approved for this V5 work. Every dashboard query remains selected-client scoped. `app.services.runtime_isolation` fails closed if V5 is pointed at a different dataset/prefix, bucket, queue, callback host or service identity.

## Nine preserved KPIs

The V4 dashboard source was inspected before implementation. Its nine metrics are retained in V5 as one responsive 3 by 3 card grid:

1. Usable Input Tax Credit
2. GST Liability on Sales
3. Estimated GST Cash Requirement
4. Purchases Without ITC
5. Confirmed Sales
6. Confirmed Purchases
7. Pending Bill Reviews
8. Reconciliation Mismatches
9. Unmatched Invoices

The first six retain INR currency formatting and existing canonical dashboard calculations. The last three remain integer count metrics. At desktop widths they render as a balanced 3×3 grid; tablet widths use two columns and narrow phones use one. The visual arrangement changes only presentation.

## New read-only dashboard preview

`GET /api/gst/bills/dashboard-preview?period=YYYY-MM` uses the existing authenticated `scope()` check and current selected-client session. The handler returns `Cache-Control: private, no-store`.

- Sales and purchase trend: last six available monthly rows up to the selected period from `app.gst.dashboard.build`, using confirmed invoice totals. Credit-note signs follow the canonical dashboard calculation.
- Purchase status: aggregate counts for the selected period, grouped by canonical invoice status. `extracted` and `needs_review` are presented as pending review. Sample records are excluded. ITC eligibility remains separate from invoice status.
- Recent invoices: latest five records for the selected business and month, deterministic date/update/id ordering, with counterparty, invoice identity, taxable amount, summed GST heads, total, ITC status, and a link to the existing authorized review flow.
- Tenant filtering: every canonical query is executed through `BillStore.query`, which injects the selected `client_id` parameter. No invoice-wide list API is used for the dashboard preview.

The six-month trend currently reuses the existing financial-year dashboard calculation, which is bounded by the existing dashboard evidence limits. If a selected year exceeds those limits, the existing dashboard limit is returned rather than silently showing incomplete values.

## AI assistant

The dashboard uses the existing `AssistantPanel` in compact presentation mode. It reuses its existing question endpoint, authorization, selected period, citations, loading/error handling, and read-only behavior. Full history and conversation management remain available on the Assistant page.

## Styling

`frontend/app/v5-theme.css` is imported last by the V5 root layout. It overrides presentation tokens and existing semantic selectors without removing route controls or changing forms, data contracts, API actions, or calculations. Analytics panels stack on mobile. Local synthetic-fixture screenshots are stored at `artifacts/v5/dashboard-desktop.png` and `artifacts/v5/dashboard-mobile.png`; their chart content is mocked test data, not a live tenant.

## Verification status

- Backend projection unit tests cover date range, status mapping, selected-client predicates, sample exclusion, recent-row bounds, payload parsing and empty state. The dashboard endpoint test covers private no-cache response and cross-tenant denial.
- Runtime isolation tests ensure V5 uses its dedicated identity/queues/callbacks and only the explicitly approved canonical store.
- Local verification: 1,037 backend tests passed and 27 were skipped; 105/105 Playwright tests passed; TypeScript `--noEmit` passed; Next.js 16.3.4 production build passed; Ruff passed. Mypy could not run because Windows Application Control blocked its native executable/module.
- Cloud deployment and authenticated live acceptance remain pending.
