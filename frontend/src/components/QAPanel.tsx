import { useEffect, useState } from "react"
import { ApiError, askQuestion, getQuestionHistory, type QAEntry } from "../lib/api"

const SUGGESTED_QUESTIONS = [
  "Is this a net-metered (solar) connection or a standard connection?",
  "How much of my bill is taxes?",
  "What are my average monthly units consumed, and how does this month compare?",
]

export function QAPanel({ billId }: { billId: string }) {
  const [history, setHistory] = useState<QAEntry[]>([])
  const [question, setQuestion] = useState("")
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [isRateLimited, setIsRateLimited] = useState(false)

  useEffect(() => {
    getQuestionHistory(billId).then(setHistory).catch(() => setHistory([]))
  }, [billId])

  async function send(q: string) {
    if (!q.trim()) return
    setError(null)
    setIsRateLimited(false)
    setBusy(true)
    try {
      const entry = await askQuestion(billId, q)
      setHistory((prev) => [...prev, entry])
      setQuestion("")
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message)
        setIsRateLimited(err.status === 429)
      } else {
        setError("Something went wrong answering that question.")
      }
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
      <h2 className="mb-3 text-lg font-semibold text-gray-900">Ask about this bill</h2>

      <div className="mb-3 flex flex-wrap gap-2">
        {SUGGESTED_QUESTIONS.map((q) => (
          <button
            key={q}
            onClick={() => send(q)}
            disabled={busy}
            className="rounded-full bg-indigo-50 px-3 py-1 text-xs text-indigo-700 hover:bg-indigo-100 disabled:opacity-50"
          >
            {q}
          </button>
        ))}
      </div>

      <div className="mb-3 max-h-80 space-y-3 overflow-y-auto">
        {history.length === 0 && <p className="text-sm text-gray-400">No questions asked yet.</p>}
        {history.map((entry, i) => (
          <div key={i} className="space-y-1">
            <div className="rounded-lg bg-gray-100 px-3 py-2 text-sm text-gray-800">{entry.question}</div>
            <div className="rounded-lg bg-indigo-50 px-3 py-2 text-sm text-indigo-900">{entry.answer}</div>
          </div>
        ))}
      </div>

      {error && (
        <div
          className={`mb-3 rounded p-2 text-sm ${
            isRateLimited ? "bg-amber-50 text-amber-800" : "bg-red-50 text-red-700"
          }`}
        >
          <p>{error}</p>
          {isRateLimited && (
            <button
              onClick={() => send(question)}
              disabled={busy || !question.trim()}
              className="mt-2 rounded bg-amber-600 px-3 py-1 text-xs font-medium text-white hover:bg-amber-700 disabled:opacity-50"
            >
              Try again
            </button>
          )}
        </div>
      )}

      <form
        onSubmit={(e) => {
          e.preventDefault()
          send(question)
        }}
        className="flex gap-2"
      >
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask a question about this bill..."
          className="flex-1 rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-indigo-400 focus:outline-none"
          disabled={busy}
        />
        <button
          type="submit"
          disabled={busy || !question.trim()}
          className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
        >
          {busy ? "Thinking..." : "Ask"}
        </button>
      </form>
    </div>
  )
}
