from typing import Literal, Optional

from pydantic import BaseModel

ProviderName = Literal["KE", "LESCO", "IESCO"]

ChargeType = Literal[
    "energy", "fixed", "fpa", "quarterly_adjustment", "surcharge", "meter_rent", "subsidy", "other"
]
TaxType = Literal["gst", "electricity_duty", "income_tax", "municipal_tax", "other_tax"]


class ChargeLine(BaseModel):
    type: ChargeType
    amount: float


class TaxLine(BaseModel):
    type: TaxType
    amount: float


class BillExtraction(BaseModel):
    provider: Optional[ProviderName] = None
    tariff: Optional[str] = None
    sanctioned_load_kw: Optional[float] = None
    bill_month: Optional[str] = None
    reading_date: Optional[str] = None
    issue_date: Optional[str] = None
    due_date: Optional[str] = None
    previous_reading: Optional[float] = None
    current_reading: Optional[float] = None
    units_consumed: Optional[float] = None
    charges: list[ChargeLine] = []
    total_charges: Optional[float] = None
    taxes: list[TaxLine] = []
    total_taxes: Optional[float] = None
    current_bill: Optional[float] = None
    arrears: Optional[float] = None
    payable_within_due_date: Optional[float] = None
    payable_after_due_date: Optional[float] = None

    # Optional consumption/payment history, used by the Level 2 calculator.
    # Not part of the submitted level1.csv schema — excluded from to_level1_json().
    history: list["HistoryMonth"] = []

    # Optional breakdown of a multi-tier L.P. SURCHARGE (some bills print more than one
    # "payable after due date" cutoff, e.g. "till 27-Aug" / "after 27-Aug"). Used by the
    # Level 2 calculator for Q4; not part of the submitted level1.csv schema, which only
    # has room for one payable_after_due_date (the highest tier, per the extraction prompt).
    surcharge_tiers: list["SurchargeTier"] = []

    def to_level1_json(self) -> dict:
        """Exact Level 1 schema for level1.csv — excludes internal fields like history."""
        return self.model_dump(exclude={"history", "surcharge_tiers"}, exclude_none=False)


class HistoryMonth(BaseModel):
    month: Optional[str] = None  # YYYY-MM
    units_consumed: Optional[float] = None
    bill_amount: Optional[float] = None
    amount_paid: Optional[float] = None
    paid: Optional[bool] = None


class SurchargeTier(BaseModel):
    until_date: Optional[str] = None  # YYYY-MM-DD, pay by this date to get this tier's amount
    payable_amount: Optional[float] = None
    surcharge_amount: Optional[float] = None  # the L.P. SURCHARGE value printed for this tier, if shown


BillExtraction.model_rebuild()
