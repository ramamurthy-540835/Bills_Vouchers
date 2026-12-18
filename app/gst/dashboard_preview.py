"""Bounded, tenant-scoped projections for the V5 dashboard widgets."""
import json
from decimal import Decimal

from app.services.gst.medallion import param


def _payload(value):
    if isinstance(value, str):
        return json.loads(value)
    return value if isinstance(value, dict) else {}


def build_preview(store, period, calculation):
    """Build chart/table data from canonical, non-sample invoice records.

    Trend data is taken from the existing canonical dashboard calculation;
    the additional queries are aggregate-only or hard limited to five rows.
    """
    monthly = [row for row in calculation.get('monthly', []) if row.get('period', '') <= period]
    trend = [{
        'period': row['period'],
        'sales': row.get('confirmed_sales', '0'),
        'purchases': row.get('confirmed_purchases', '0'),
    } for row in monthly[-6:]]

    table = store.table('gold', 'gst_invoice')
    common = "client_id=@client_id AND period=@period AND COALESCE(JSON_VALUE(payload,'$.sample'),'false')!='true'"
    counts = store.query(f'''SELECT status, COUNT(*) AS count
        FROM {table} WHERE {common} AND direction='purchase'
        GROUP BY status''', [param('period', period)])
    status_counts = {'confirmed': 0, 'pending': 0, 'rejected': 0, 'other': 0}
    for row in counts:
        status = row.get('status')
        count = int(row.get('count') or 0)
        key = 'pending' if status in {'extracted', 'needs_review'} else status
        if key not in status_counts:
            key = 'other'
        status_counts[key] += count

    rows = store.query(f'''SELECT invoice_id, direction, invoice_number, invoice_date,
        taxable_value, cgst, sgst, igst, cess, invoice_total, status, payload
        FROM {table} WHERE {common}
        ORDER BY invoice_date DESC NULLS LAST, updated_at DESC, invoice_id DESC LIMIT 5''',
        [param('period', period)])
    recent = []
    for row in rows:
        payload = _payload(row.get('payload'))
        direction = row.get('direction') or payload.get('direction') or 'purchase'
        counterparty_key = 'recipient_legal_name' if direction == 'sale' else 'supplier_legal_name'
        counterparty = payload.get(counterparty_key) or payload.get('supplier_legal_name') or 'Name not recorded'
        itc = payload.get('itc') if isinstance(payload.get('itc'), dict) else {}
        tax_amount = sum((Decimal(str(row.get(head) or '0')) for head in ('cgst', 'sgst', 'igst', 'cess')), Decimal('0'))
        recent.append({
            'invoice_id': row.get('invoice_id'),
            'direction': direction,
            'invoice_number': row.get('invoice_number') or payload.get('invoice_number') or 'No invoice number',
            'invoice_date': str(row.get('invoice_date') or payload.get('invoice_date') or ''),
            'counterparty': counterparty,
            'taxable_value': str(row.get('taxable_value') if row.get('taxable_value') is not None
                                 else (payload.get('totals') or {}).get('taxable_value', '0')),
            'tax_amount': str(tax_amount),
            'invoice_total': str(row.get('invoice_total') if row.get('invoice_total') is not None
                                  else (payload.get('totals') or {}).get('invoice_total', '0')),
            'status': row.get('status') or payload.get('status') or 'extracted',
            'invoice_type': payload.get('invoice_type') or 'tax_invoice',
            'itc_status': itc.get('eligibility', 'not_applicable' if direction == 'sale' else 'pending_review'),
        })
    return {'period': period, 'trend': trend, 'purchase_status': status_counts,
            'purchase_invoice_count': sum(status_counts.values()), 'recent_invoices': recent}
