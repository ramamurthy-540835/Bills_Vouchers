from app.gst.dashboard_preview import build_preview
from app.services.gst.medallion import param


class PreviewStore:
    client_id = 'tenant-one'

    def __init__(self, responses):
        self.responses = iter(responses)
        self.queries = []

    def table(self, dataset, name):
        return f'`isolated.{dataset}.{name}`'

    def query(self, sql, params=()):
        self.queries.append((sql, [param('client_id', self.client_id), *params]))
        return next(self.responses)


def test_preview_limits_trend_to_six_months_through_selected_period():
    monthly = [{'period': f'2026-{month:02}', 'confirmed_sales': str(month * 100),
                'confirmed_purchases': str(month * 50)} for month in range(4, 13)]
    monthly += [{'period': '2027-01', 'confirmed_sales': '9999', 'confirmed_purchases': '9999'}]
    store = PreviewStore([[], []])

    result = build_preview(store, '2026-10', {'monthly': monthly})

    assert [row['period'] for row in result['trend']] == [
        '2026-05', '2026-06', '2026-07', '2026-08', '2026-09', '2026-10']
    assert result['trend'][-1] == {'period': '2026-10', 'sales': '1000', 'purchases': '500'}


def test_preview_purchase_status_mapping_is_bounded_and_tenant_scoped():
    store = PreviewStore([
        [{'status': 'confirmed', 'count': 2}, {'status': 'extracted', 'count': 1},
         {'status': 'needs_review', 'count': 3}, {'status': 'rejected', 'count': 1},
         {'status': 'future_state', 'count': 1}],
        [],
    ])

    result = build_preview(store, '2026-10', {'monthly': []})

    assert result['purchase_status'] == {'confirmed': 2, 'pending': 4, 'rejected': 1, 'other': 1}
    assert result['purchase_invoice_count'] == 8
    sql, params = store.queries[0]
    assert 'client_id=@client_id' in sql and "direction='purchase'" in sql
    assert "COALESCE(JSON_VALUE(payload,'$.sample'),'false')!='true'" in sql
    assert {parameter.name for parameter in params} == {'client_id', 'period'}
    assert store.queries[1][0].endswith('LIMIT 5')
    assert 'client_id=@client_id' in store.queries[1][0]


def test_preview_maps_recent_purchase_and_sale_names_and_itc_status():
    purchase = {'invoice_id': 'inv-p', 'direction': 'purchase', 'invoice_number': 'P-1',
                'invoice_date': '2026-10-02', 'invoice_total': '118.00', 'status': 'confirmed',
                'payload': {'supplier_legal_name': 'Example Supplier',
                            'itc': {'eligibility': 'eligible'}}}
    sale = {'invoice_id': 'inv-s', 'direction': 'sale', 'invoice_number': 'S-1',
            'invoice_date': '2026-10-01', 'invoice_total': '236.00', 'status': 'needs_review',
            'payload': '{"recipient_legal_name":"Example Customer","totals":{"invoice_total":"236.00"}}'}
    result = build_preview(PreviewStore([[], [purchase, sale]]), '2026-10', {'monthly': []})

    assert result['recent_invoices'][0]['counterparty'] == 'Example Supplier'
    assert result['recent_invoices'][0]['itc_status'] == 'eligible'
    assert result['recent_invoices'][1]['counterparty'] == 'Example Customer'
    assert result['recent_invoices'][1]['itc_status'] == 'not_applicable'
    assert result['recent_invoices'][1]['status'] == 'needs_review'


def test_preview_empty_business_returns_real_empty_states():
    result = build_preview(PreviewStore([[], []]), '2026-10', {'monthly': []})
    assert result['trend'] == []
    assert result['purchase_invoice_count'] == 0
    assert result['recent_invoices'] == []
