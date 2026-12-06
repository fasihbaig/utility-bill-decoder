import { useEffect, useState } from "react"
import { BillDetails, BillDetailsSkeleton } from "./components/BillDetails"
import { ExportPanel } from "./components/ExportPanel"
import { QAPanel } from "./components/QAPanel"
import { ResultsPage } from "./components/ResultsPage"
import { UploadPanel } from "./components/UploadPanel"
import type { BillExtraction } from "./lib/api"

type ProcessedBill = { billId: string; imageUrl: string; bill: BillExtraction }
type View = "home" | "results"

function pathToView(path: string): View {
  return path.replace(/\/+$/, "") === "/results" ? "results" : "home"
}

function viewToPath(view: View): string {
  return view === "results" ? "/results" : "/"
}

function Header({ view, onNavigate }: { view: View; onNavigate: (view: View) => void }) {
  const [menuOpen, setMenuOpen] = useState(false)

  return (
    <header className="relative border-b border-gray-200 bg-white px-6 py-4">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-xl font-bold text-gray-900">Utility Bill Decoder</h1>
          <p className="text-sm text-gray-500">
            Upload a KE / LESCO / IESCO electricity bill, review the extracted details, and ask questions about it.
          </p>
        </div>
        <button
          aria-label="Menu"
          onClick={() => setMenuOpen((open) => !open)}
          className="rounded p-2 text-gray-500 hover:bg-gray-100"
        >
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M3 6h18M3 12h18M3 18h18" strokeLinecap="round" />
          </svg>
        </button>
      </div>

      {menuOpen && (
        <div className="absolute right-6 top-14 z-10 w-44 rounded-lg border border-gray-200 bg-white py-1 shadow-lg">
          <button
            onClick={() => {
              onNavigate("home")
              setMenuOpen(false)
            }}
            className={`block w-full px-4 py-2 text-left text-sm hover:bg-gray-50 ${
              view === "home" ? "font-semibold text-indigo-600" : "text-gray-700"
            }`}
          >
            Home
          </button>
          <button
            onClick={() => {
              onNavigate("results")
              setMenuOpen(false)
            }}
            className={`block w-full px-4 py-2 text-left text-sm hover:bg-gray-50 ${
              view === "results" ? "font-semibold text-indigo-600" : "text-gray-700"
            }`}
          >
            Results
          </button>
        </div>
      )}
    </header>
  )
}

function App() {
  const [view, setViewState] = useState<View>(() => pathToView(window.location.pathname))
  const [processed, setProcessed] = useState<ProcessedBill | null>(null)
  const [isProcessing, setIsProcessing] = useState(false)

  function navigate(next: View) {
    setViewState(next)
    const path = viewToPath(next)
    if (window.location.pathname !== path) {
      window.history.pushState(null, "", path)
    }
  }

  useEffect(() => {
    function onPopState() {
      setViewState(pathToView(window.location.pathname))
    }
    window.addEventListener("popstate", onPopState)
    return () => window.removeEventListener("popstate", onPopState)
  }, [])

  return (
    <div className="min-h-screen bg-gray-50">
      <Header view={view} onNavigate={navigate} />

      {view === "results" ? (
        <ResultsPage />
      ) : (
        <main className="mx-auto max-w-5xl space-y-6 px-6 py-6">
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="space-y-6">
              <UploadPanel
                onStart={() => {
                  setProcessed(null)
                  setIsProcessing(true)
                }}
                onProcessed={(billId, imageUrl, bill) => {
                  setProcessed({ billId, imageUrl, bill })
                  setIsProcessing(false)
                }}
                onError={() => setIsProcessing(false)}
                onClear={() => {
                  setProcessed(null)
                  setIsProcessing(false)
                }}
              />
              {processed && (
                <div className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
                  <h2 className="mb-3 text-lg font-semibold text-gray-900">Original bill</h2>
                  <img src={processed.imageUrl} alt="Uploaded bill" className="max-h-96 rounded border" />
                </div>
              )}
            </div>

            <div className="space-y-6">
              {isProcessing ? (
                <BillDetailsSkeleton />
              ) : processed ? (
                <>
                  <BillDetails bill={processed.bill} />
                  <QAPanel billId={processed.billId} />
                </>
              ) : (
                <div className="flex h-full items-center justify-center rounded-xl border border-dashed border-gray-300 bg-white p-10 text-sm text-gray-400">
                  Upload a bill to see its extracted details here.
                </div>
              )}
            </div>
          </div>

          <ExportPanel />
        </main>
      )}
    </div>
  )
}

export default App
