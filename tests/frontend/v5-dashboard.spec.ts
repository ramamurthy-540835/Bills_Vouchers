import {test,expect} from '../../frontend/node_modules/@playwright/test'

const projection={
 period:'2026-09',
 trend:[
  {period:'2026-04',sales:'150000.00',purchases:'92000.00'},
  {period:'2026-05',sales:'184500.00',purchases:'104000.00'},
  {period:'2026-06',sales:'201000.00',purchases:'168000.00'},
  {period:'2026-07',sales:'190000.00',purchases:'143000.00'},
  {period:'2026-08',sales:'245000.00',purchases:'188000.00'},
  {period:'2026-09',sales:'268000.00',purchases:'198500.00'},
 ],
 purchase_status:{confirmed:8,pending:2,rejected:1,other:0},purchase_invoice_count:11,
 recent_invoices:[{invoice_id:'invoice-1',direction:'purchase',invoice_number:'PUR-2026-019',invoice_date:'2026-09-29',counterparty:'Synthetic Components Ltd',taxable_value:'100000.00',tax_amount:'18000.00',invoice_total:'118000.00',status:'confirmed',itc_status:'eligible'}]
}

test.beforeEach(async({request,context,baseURL})=>{
 test.skip(Boolean(process.env.BV_TEST_URL),'Local synthetic dashboard fixture only')
 await request.post('http://127.0.0.1:8103/__test__/reset')
 await context.addCookies([{name:'session',value:'local-browser-test',url:baseURL!}])
})

test('nine live KPI cards and actual dashboard widgets fit desktop and mobile',async({page})=>{
 await page.route('**/api/gst/bills/dashboard-preview?*',route=>route.fulfill({json:projection}))
 await page.goto('/gst/workspace?period=2026-09')
 const kpis=page.getByRole('region',{name:'GST summary'})
 await expect(kpis.locator('.v5-kpi-card')).toHaveCount(9)
 await expect(kpis).toContainText('Usable Input Tax Credit')
 await expect(kpis).toContainText('Pending bill reviews')
 await expect(page.getByRole('heading',{name:'Sales & Purchase Trend'})).toBeVisible()
 await expect(page.getByRole('img',{name:'Sales and purchase trend for 6 months'})).toBeVisible()
 await expect(page.getByRole('img',{name:/11 purchase invoices/})).toBeVisible()
 const recent=page.getByRole('region',{name:'Business activity overview'}).getByRole('table')
 await expect(recent.getByRole('columnheader')).toHaveText(['Supplier / Customer','Invoice No','Date','Taxable Value','GST','Total','ITC Status','Actions'])
 await expect(recent).toContainText('Synthetic Components Ltd')
 await expect(recent.getByRole('link',{name:'Review'})).toHaveAttribute('href','/bills?period=2026-09&invoice=invoice-1')
 await page.setViewportSize({width:1440,height:900})
 await page.screenshot({path:'../artifacts/v5/dashboard-desktop.png',fullPage:true})
 await page.setViewportSize({width:390,height:844})
 await expect(page.getByRole('button',{name:'What is my cash requirement?'})).toBeVisible()
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBeTruthy()
 await page.screenshot({path:'../artifacts/v5/dashboard-mobile.png',fullPage:true})
})

test('dashboard widgets expose clear empty and provider error states',async({page})=>{
 await page.route('**/api/gst/bills/dashboard-preview?*',route=>route.fulfill({json:{period:'2026-09',trend:[],purchase_status:{confirmed:0,pending:0,rejected:0,other:0},purchase_invoice_count:0,recent_invoices:[]}}))
 await page.goto('/gst/workspace?period=2026-09')
 await expect(page.getByText('No purchase invoices recorded for this month.')).toBeVisible()
 await expect(page.getByText('No invoices recorded for this month yet.')).toBeVisible()
 await page.route('**/api/gst/bills/dashboard-preview?*',route=>route.fulfill({status:503,json:{detail:'Private backend detail must not be exposed'}}))
 await page.reload()
 await expect(page.getByText('Private backend detail must not be exposed')).toHaveCount(0)
 await expect(page.getByRole('alert').filter({hasText:'Dashboard charts could not be loaded. Please retry.'}).first()).toBeVisible()
 await expect(page.getByRole('button',{name:'Retry charts'}).first()).toBeVisible()
})
