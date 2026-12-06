import { useEffect, useState } from "react"
import { getLevel1Rows, getLevel2Rows, type Level1Row, type Level2Row } from "../lib/api"

const LEVEL1_COLUMNS: { key: keyof Level1Row["data"]; label: string }[] = [
  { key: "provider", label: "Provider" },
  { key: "tariff", label: "Tariff" },
  { key: "sanctioned_load_kw", label: "Load (kW)" },
  { key: "bill_month", label: "Bill month" },
  { key: "due_date", label: "Due date" },
  { key: "units_consumed", label: "Units" },
  { key: "total_charges", label: "Total charges" },
  { key: "total_taxes", label: "Total taxes" },
  { key: "current_bill", label: "Current bill" },
  { key: "arrears", label: "Arrears" },
  { key: "payable_within_due_date", label: "Payable (within due)" },
  { key: "payable_after_due_date", label: "Payable (after due)" },
]

function cell(value: unknown): string {
  if (value === null || value === undefined) return "-"
  if (Array.isArray(value)) return value.length === 0 ? "[]" : JSON.stringify(value)
  return String(value)
}

function Level1Table({ rows }: { rows: Level1Row[] }) {
  if (rows.length === 0) {
    return <p className="text-sm text-gray-400">No rows yet - process a bill to populate level1.csv.</p>
  }
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead>
          <tr className="border-b border-gray-200 text-gray-500">
            <th className="py-2 pr-3">bill_id</th>
            {LEVEL1_COLUMNS.map((col) => (
              <th key={col.key} className="py-2 pr-3 whitespace-nowrap">
                {col.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.bill_id} className="border-b border-gray-100 align-top">
              <td className="py-2 pr-3 font-mono text-xs">{row.bill_id}</td>
              {LEVEL1_COLUMNS.map((col) => (
                <td key={col.key} className="py-2 pr-3 whitespace-nowrap">
                  {cell(row.data[col.key])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function Level2Table({ rows }: { rows: Level2Row[] }) {
  const allBillIds = Array.from(new Set(rows.map((r) => r.bill_id)))
  const [search, setSearch] = useState("")
  const [index, setIndex] = useState(0)

  const billIds = allBillIds.filter((id) => id.toLowerCase().includes(search.trim().toLowerCase()))
  const clampedIndex = billIds.length === 0 ? 0 : Math.min(index, billIds.length - 1)
  const currentBillId = billIds[clampedIndex]

  function updateSearch(value: string) {
    setSearch(value)
    setIndex(0)
  }

  if (rows.length === 0) {
    return <p className="text-sm text-gray-400">No rows yet - process a bill to populate level2.csv.</p>
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-3">
        <input
          type="text"
          value={search}
          onChange={(e) => updateSearch(e.target.value)}
          placeholder="Search bill_id, e.g. IESCO_0002"
          className="w-64 rounded border border-gray-300 px-3 py-1.5 text-sm focus:border-indigo-400 focus:outline-none"
        />
        {billIds.length > 0 && (
          <div className="flex items-center gap-2">
            <button
              onClick={() => setIndex((i) => Math.max(0, i - 1))}
              disabled={clampedIndex === 0}
              className="rounded border border-gray-300 px-2 py-1 text-xs font-medium text-gray-600 hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-40"
            >
              Back
            </button>
            <span className="text-xs text-gray-500">
              {clampedIndex + 1} of {billIds.length}
            </span>
            <button
              onClick={() => setIndex((i) => Math.min(billIds.length - 1, i + 1))}
              disabled={clampedIndex === billIds.length - 1}
              className="rounded border border-gray-300 px-2 py-1 text-xs font-medium text-gray-600 hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-40"
            >
              Next
            </button>
          </div>
        )}
      </div>

      {billIds.length === 0 ? (
        <p className="text-sm text-gray-400">No bill_id matches "{search}".</p>
      ) : (
        <div>
          <h3 className="mb-2 font-mono text-xs font-semibold text-gray-600">{currentBillId}</h3>
          <table className="w-full text-left text-sm">
            <tbody>
              {rows
                .filter((r) => r.bill_id === currentBillId)
                .map((r) => (
                  <tr key={r.question_id} className="border-b border-gray-100 align-top">
                    <td className="w-16 py-2 pr-3 font-mono text-xs text-gray-400">{r.question_id}</td>
                    <td className="w-80 py-2 pr-3 text-gray-700">{r.question}</td>
                    <td className="py-2 text-gray-900">{r.answer}</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

export function ResultsPage() {
  const [tab, setTab] = useState<"level1" | "level2">("level1")
  const [level1, setLevel1] = useState<Level1Row[]>([])
  const [level2, setLevel2] = useState<Level2Row[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    setLoading(true)
    Promise.all([getLevel1Rows(), getLevel2Rows()])
      .then(([l1, l2]) => {
        setLevel1(l1)
        setLevel2(l2)
      })
      .catch(() => setError("Failed to load results."))
      .finally(() => setLoading(false))
  }, [])

  return (
    <div className="mx-auto max-w-6xl space-y-4 px-6 py-6">
      <div className="flex items-center justify-between">
        <h1 className="text-lg font-semibold text-gray-900">Results</h1>
        <div className="flex gap-2">
          <button
            onClick={() => setTab("level1")}
            className={`rounded px-3 py-1.5 text-sm font-medium ${
              tab === "level1" ? "bg-indigo-600 text-white" : "bg-white text-gray-600 border border-gray-200"
            }`}
          >
            level1.csv ({level1.length})
          </button>
          <button
            onClick={() => setTab("level2")}
            className={`rounded px-3 py-1.5 text-sm font-medium ${
              tab === "level2" ? "bg-indigo-600 text-white" : "bg-white text-gray-600 border border-gray-200"
            }`}
          >
            level2.csv ({level2.length})
          </button>
        </div>
      </div>

      <div className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
        {loading ? (
          <p className="text-sm text-gray-400">Loading...</p>
        ) : error ? (
          <p className="text-sm text-red-600">{error}</p>
        ) : tab === "level1" ? (
          <Level1Table rows={level1} />
        ) : (
          <Level2Table rows={level2} />
        )}
      </div>
    </div>
  )
}
