import type { BillExtraction, HistoryMonth, SurchargeTier } from "../lib/api"

function fmt(value: number | string | null): string {
  if (value === null || value === undefined) return "—"
  return typeof value === "number" ? value.toLocaleString() : value
}

function sortHistoryByMonth(history: HistoryMonth[]): HistoryMonth[] {
  // month is "YYYY-MM", so a plain string comparison already sorts chronologically;
  // rows with no month are pushed to the end instead of sorting first.
  return [...history].sort((a, b) => {
    if (!a.month && !b.month) return 0
    if (!a.month) return 1
    if (!b.month) return -1
    return a.month.localeCompare(b.month)
  })
}

export function BillDetailsSkeleton() {
  return (
    <div className="animate-pulse rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
      <div className="mb-4 h-5 w-40 rounded bg-gray-200" />
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        {Array.from({ length: 9 }).map((_, i) => (
          <div key={i} className="space-y-2">
            <div className="h-3 w-16 rounded bg-gray-100" />
            <div className="h-4 w-20 rounded bg-gray-200" />
          </div>
        ))}
      </div>
      <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-2">
        {Array.from({ length: 4 }).map((_, i) => (
          <div key={i} className="h-16 rounded-lg bg-gray-100" />
        ))}
      </div>
    </div>
  )
}

export function BillDetails({ bill }: { bill: BillExtraction }) {
  return (
    <div className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
      <h2 className="mb-4 text-lg font-semibold text-gray-900">Extracted details</h2>

      <div className="grid grid-cols-2 gap-3 text-sm sm:grid-cols-3">
        <Field label="Provider" value={fmt(bill.provider)} />
        <Field label="Tariff" value={fmt(bill.tariff)} />
        <Field label="Sanctioned load (kW)" value={fmt(bill.sanctioned_load_kw)} />
        <Field label="Bill month" value={fmt(bill.bill_month)} />
        <Field label="Reading date" value={fmt(bill.reading_date)} />
        <Field label="Issue date" value={fmt(bill.issue_date)} />
        <Field label="Due date" value={fmt(bill.due_date)} />
        <Field label="Previous reading" value={fmt(bill.previous_reading)} />
        <Field label="Current reading" value={fmt(bill.current_reading)} />
        <Field label="Units consumed" value={fmt(bill.units_consumed)} />
        <Field label="Arrears" value={fmt(bill.arrears)} />
      </div>

      <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-2">
        <SummaryCard label="Current bill" value={bill.current_bill} highlight />
        <SummaryCard label="Payable within due date" value={bill.payable_within_due_date} />
        <SummaryCard label="Payable after due date" value={bill.payable_after_due_date} />
        <SummaryCard label="Total charges / taxes" value={bill.total_charges} secondary={bill.total_taxes} />
      </div>

      <SurchargeTierTable tiers={bill.surcharge_tiers} />

      <LineItemTable title="Charges" rows={bill.charges} />
      <LineItemTable title="Taxes" rows={bill.taxes} />

      {bill.history.length > 0 && (
        <div className="mt-5">
          <h3 className="mb-2 text-sm font-semibold text-gray-700">Consumption / payment history</h3>
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-gray-200 text-gray-500">
                <th className="py-1">Month</th>
                <th className="py-1">Units</th>
                <th className="py-1">Bill</th>
                <th className="py-1">Amount paid</th>
                <th className="py-1">Paid</th>
              </tr>
            </thead>
            <tbody>
              {sortHistoryByMonth(bill.history).map((h, i) => (
                <tr key={i} className="border-b border-gray-100">
                  <td className="py-1">{fmt(h.month)}</td>
                  <td className="py-1">{fmt(h.units_consumed)}</td>
                  <td className="py-1">{fmt(h.bill_amount)}</td>
                  <td className="py-1">{fmt(h.amount_paid)}</td>
                  <td className="py-1">{h.paid === null ? "—" : h.paid ? "Yes" : "No"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

function Field({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <div className="text-xs uppercase tracking-wide text-gray-400">{label}</div>
      <div className="font-medium text-gray-800">{value}</div>
    </div>
  )
}

function SummaryCard({
  label,
  value,
  secondary,
  highlight,
}: {
  label: string
  value: number | null
  secondary?: number | null
  highlight?: boolean
}) {
  return (
    <div className={`rounded-lg p-3 ${highlight ? "bg-indigo-50" : "bg-gray-50"}`}>
      <div className="text-xs uppercase tracking-wide text-gray-400">{label}</div>
      <div className={`text-lg font-semibold ${highlight ? "text-indigo-700" : "text-gray-800"}`}>
        PKR {fmt(value)}
        {secondary !== undefined && (
          <span className="ml-1 text-sm font-normal text-gray-500">/ {fmt(secondary ?? null)}</span>
        )}
      </div>
    </div>
  )
}

function SurchargeTierTable({ tiers }: { tiers: SurchargeTier[] }) {
  if (tiers.length === 0) return null
  return (
    <div className="mt-5">
      <h3 className="mb-2 text-sm font-semibold text-gray-700">L.P. surcharge if paid late</h3>
      <table className="w-full text-left text-sm">
        <thead>
          <tr className="border-b border-gray-200 text-gray-500">
            <th className="py-1">Pay by</th>
            <th className="py-1">Payable amount (PKR)</th>
            <th className="py-1">Surcharge (PKR)</th>
          </tr>
        </thead>
        <tbody>
          {tiers.map((t, i) => (
            <tr key={i} className="border-b border-gray-100">
              <td className="py-1">{fmt(t.until_date)}</td>
              <td className="py-1">{fmt(t.payable_amount)}</td>
              <td className="py-1">{fmt(t.surcharge_amount)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function LineItemTable({ title, rows }: { title: string; rows: { type: string; amount: number }[] }) {
  if (rows.length === 0) return null
  return (
    <div className="mt-5">
      <h3 className="mb-2 text-sm font-semibold text-gray-700">{title}</h3>
      <table className="w-full text-left text-sm">
        <thead>
          <tr className="border-b border-gray-200 text-gray-500">
            <th className="py-1">Type</th>
            <th className="py-1">Amount (PKR)</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i} className="border-b border-gray-100">
              <td className="py-1">{r.type}</td>
              <td className="py-1">{fmt(r.amount)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
