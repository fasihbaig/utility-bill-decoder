import { useRef, useState } from "react"
import { ApiError, processBill, uploadBill, type BillExtraction } from "../lib/api"

type Props = {
  onStart: () => void
  onProcessed: (billId: string, imageUrl: string, bill: BillExtraction) => void
  onError: () => void
  onClear: () => void
}

export function UploadPanel({ onStart, onProcessed, onError, onClear }: Props) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [busy, setBusy] = useState<"idle" | "uploading" | "processing">("idle")
  const [error, setError] = useState<string | null>(null)
  const [isRateLimited, setIsRateLimited] = useState(false)
  const [csvSyncWarning, setCsvSyncWarning] = useState(false)
  const [previewUrl, setPreviewUrl] = useState<string | null>(null)
  const [lastFile, setLastFile] = useState<File | null>(null)
  const [lastBillId, setLastBillId] = useState<string | null>(null)

  const busyNow = busy !== "idle"

  function clearAll() {
    if (busyNow) return
    setError(null)
    setIsRateLimited(false)
    setCsvSyncWarning(false)
    setPreviewUrl(null)
    setLastFile(null)
    setLastBillId(null)
    if (inputRef.current) inputRef.current.value = ""
    onClear()
  }

  async function handleFile(file: File) {
    setError(null)
    setIsRateLimited(false)
    setCsvSyncWarning(false)
    setPreviewUrl(URL.createObjectURL(file))
    setLastFile(file)
    onStart()
    try {
      setBusy("uploading")
      const { bill_id } = await uploadBill(file)
      setLastBillId(bill_id)
      setBusy("processing")
      const { bill, csv_synced } = await processBill(bill_id)
      setCsvSyncWarning(!csv_synced)
      onProcessed(bill_id, URL.createObjectURL(file), bill)
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message)
        setIsRateLimited(err.status === 429)
      } else {
        setError("Something went wrong while processing the bill.")
      }
      onError()
    } finally {
      setBusy("idle")
    }
  }

  async function retryCsvSync() {
    if (!lastBillId) return
    setBusy("processing")
    try {
      const { csv_synced } = await processBill(lastBillId)
      setCsvSyncWarning(!csv_synced)
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message)
        setIsRateLimited(err.status === 429)
      }
    } finally {
      setBusy("idle")
    }
  }

  return (
    <div className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
      <div className="mb-3 flex items-center justify-between">
        <h2 className="text-lg font-semibold text-gray-900">Upload a bill</h2>
        {(previewUrl || error) && (
          <button
            onClick={clearAll}
            disabled={busyNow}
            className="rounded border border-gray-300 px-3 py-1 text-xs font-medium text-gray-600 hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-50"
          >
            Clear
          </button>
        )}
      </div>
      <div
        className={`flex flex-col items-center justify-center rounded-lg border-2 border-dashed p-8 text-center ${
          busyNow
            ? "cursor-not-allowed border-gray-200 bg-gray-50 opacity-60"
            : "cursor-pointer border-gray-300 hover:border-indigo-400"
        }`}
        onClick={() => !busyNow && inputRef.current?.click()}
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault()
          if (busyNow) return
          const file = e.dataTransfer.files?.[0]
          if (file) handleFile(file)
        }}
      >
        {previewUrl ? (
          <img src={previewUrl} alt="Bill preview" className="mb-3 max-h-64 rounded shadow" />
        ) : (
          <p className="text-sm text-gray-500">
            {busyNow ? "Processing - please wait..." : "Click or drag a bill image here (PNG/JPG)"}
          </p>
        )}
        <input
          ref={inputRef}
          type="file"
          accept="image/png,image/jpeg"
          className="hidden"
          disabled={busyNow}
          onChange={(e) => {
            const file = e.target.files?.[0]
            if (file) handleFile(file)
          }}
        />
      </div>

      {busy !== "idle" && (
        <p className="mt-3 text-sm text-indigo-600">
          {busy === "uploading" ? "Uploading..." : "Extracting bill details - this can take a few seconds..."}
        </p>
      )}
      {error && (
        <div
          className={`mt-3 rounded p-2 text-sm ${
            isRateLimited ? "bg-amber-50 text-amber-800" : "bg-red-50 text-red-700"
          }`}
        >
          <p>{error}</p>
          {isRateLimited && lastFile && (
            <button
              onClick={() => handleFile(lastFile)}
              disabled={busy !== "idle"}
              className="mt-2 rounded bg-amber-600 px-3 py-1 text-xs font-medium text-white hover:bg-amber-700 disabled:opacity-50"
            >
              Try again
            </button>
          )}
        </div>
      )}
      {!error && csvSyncWarning && (
        <div className="mt-3 rounded bg-amber-50 p-2 text-sm text-amber-800">
          <p>Bill details extracted, but updating level1.csv/level2.csv hit a rate limit.</p>
          <button
            onClick={retryCsvSync}
            disabled={busy !== "idle"}
            className="mt-2 rounded bg-amber-600 px-3 py-1 text-xs font-medium text-white hover:bg-amber-700 disabled:opacity-50"
          >
            Retry CSV update
          </button>
        </div>
      )}
    </div>
  )
}
