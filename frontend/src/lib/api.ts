export type ChargeLine = { type: string; amount: number }
export type TaxLine = { type: string; amount: number }
export type HistoryMonth = {
  month: string | null
  units_consumed: number | null
  bill_amount: number | null
  amount_paid: number | null
  paid: boolean | null
}
export type SurchargeTier = {
  until_date: string | null
  payable_amount: number | null
  surcharge_amount: number | null
}

export type BillExtraction = {
  provider: string | null
  tariff: string | null
  sanctioned_load_kw: number | null
  bill_month: string | null
  reading_date: string | null
  issue_date: string | null
  due_date: string | null
  previous_reading: number | null
  current_reading: number | null
  units_consumed: number | null
  charges: ChargeLine[]
  total_charges: number | null
  taxes: TaxLine[]
  total_taxes: number | null
  current_bill: number | null
  arrears: number | null
  payable_within_due_date: number | null
  payable_after_due_date: number | null
  history: HistoryMonth[]
  surcharge_tiers: SurchargeTier[]
}

export type QAEntry = { question: string; answer: string }

class ApiError extends Error {
  status: number
  constructor(message: string, status: number) {
    super(message)
    this.status = status
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, init)
  if (!res.ok) {
    const body = await res.json().catch(() => ({ detail: res.statusText }))
    throw new ApiError(body.detail ?? res.statusText, res.status)
  }
  return res.json() as Promise<T>
}

export function uploadBill(file: File): Promise<{ bill_id: string; status: string }> {
  const form = new FormData()
  form.append("file", file)
  return request("/api/bills/upload", { method: "POST", body: form })
}

export function processBill(
  billId: string,
  opts: { extraction_mode?: string | null; llm_provider?: string | null } = {},
): Promise<{ bill_id: string; status: string; bill: BillExtraction; csv_synced: boolean }> {
  return request(`/api/bills/${billId}/process`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(opts),
  })
}

export function getBillImageUrl(billId: string): string {
  return `/api/bills/${billId}/image`
}

export function askQuestion(
  billId: string,
  question: string,
  llmProvider?: string | null,
): Promise<QAEntry> {
  return request(`/api/bills/${billId}/questions`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, llm_provider: llmProvider ?? null }),
  })
}

export function getQuestionHistory(billId: string): Promise<QAEntry[]> {
  return request(`/api/bills/${billId}/questions`)
}

export function generateExports(body: {
  bills_dir: string
  level1_template: string
  level2_template: string
  extraction_mode?: string | null
  llm_provider?: string | null
}): Promise<{ level1_rows: number; level2_rows: number; output_dir: string }> {
  return request("/api/exports/generate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  })
}

export type Level1Row = { bill_id: string; data: BillExtraction }
export type Level2Row = { bill_id: string; question_id: string; question: string; answer: string }

export function getLevel1Rows(): Promise<Level1Row[]> {
  return request("/api/exports/level1/rows")
}

export function getLevel2Rows(): Promise<Level2Row[]> {
  return request("/api/exports/level2/rows")
}

export { ApiError }
