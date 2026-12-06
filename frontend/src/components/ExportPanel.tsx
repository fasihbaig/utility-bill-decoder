import { useState } from "react"
import { ApiError, generateExports } from "../lib/api"

export function ExportPanel() {
  const [billsDir, setBillsDir] = useState("../../test/bills")
  const [level1Template, setLevel1Template] = useState("../../test/csv/level1.csv")
  const [level2Template, setLevel2Template] = useState("../../test/csv/level2.csv")
  const [busy, setBusy] = useState(false)
  const [result, setResult] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [isRateLimited, setIsRateLimited] = useState(false)

  async function handleGenerate() {
    setBusy(true)
    setError(null)
    setIsRateLimited(false)
    setResult(null)
    try {
      const res = await generateExports({
        bills_dir: billsDir,
        level1_template: level1Template,
        level2_template: level2Template,
      })
      setResult(`Generated ${res.level1_rows} level1 rows and ${res.level2_rows} level2 rows in ${res.output_dir}`)
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message)
        setIsRateLimited(err.status === 429)
      } else {
        setError("Export generation failed.")
      }
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
      <h2 className="mb-3 text-lg font-semibold text-gray-900">Generate results for a folder of bills</h2>
      <p className="mb-3 text-xs text-gray-500">
        Paths are relative to the backend process's working directory (run uvicorn from <code>backend/</code>).
      </p>

      <div className="mb-3 space-y-2 text-sm">
        <LabeledInput label="Bills folder" value={billsDir} onChange={setBillsDir} />
        <LabeledInput label="level1.csv template" value={level1Template} onChange={setLevel1Template} />
        <LabeledInput label="level2.csv template" value={level2Template} onChange={setLevel2Template} />
      </div>

      <button
        onClick={handleGenerate}
        disabled={busy}
        className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
      >
        {busy ? "Generating... this can take several minutes" : "Generate level1.csv & level2.csv"}
      </button>

      {result && (
        <div className="mt-3 space-y-2">
          <p className="rounded bg-green-50 p-2 text-sm text-green-700">{result}</p>
          <div className="flex gap-3 text-sm">
            <a className="text-indigo-600 hover:underline" href="/api/exports/level1.csv">
              Download level1.csv
            </a>
            <a className="text-indigo-600 hover:underline" href="/api/exports/level2.csv">
              Download level2.csv
            </a>
          </div>
        </div>
      )}
      {error && (
        <div
          className={`mt-3 rounded p-2 text-sm ${
            isRateLimited ? "bg-amber-50 text-amber-800" : "bg-red-50 text-red-700"
          }`}
        >
          <p>{error}</p>
          {isRateLimited && (
            <button
              onClick={handleGenerate}
              disabled={busy}
              className="mt-2 rounded bg-amber-600 px-3 py-1 text-xs font-medium text-white hover:bg-amber-700 disabled:opacity-50"
            >
              Try again
            </button>
          )}
        </div>
      )}
    </div>
  )
}

function LabeledInput({
  label,
  value,
  onChange,
}: {
  label: string
  value: string
  onChange: (v: string) => void
}) {
  return (
    <label className="block">
      <span className="mb-1 block text-xs text-gray-500">{label}</span>
      <input
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:border-indigo-400 focus:outline-none"
      />
    </label>
  )
}
