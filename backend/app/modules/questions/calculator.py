"""Deterministic facts for the 12 fixed Level 2 questions. Every function returns a dict with
at least {"available": bool}; when False, the caller must say the bill doesn't provide enough
info rather than let the LLM guess. The LLM is only ever handed these facts to phrase in English."""

from app.modules.extraction.schemas import BillExtraction, HistoryMonth

_SUMMER_MONTHS = {6, 7, 8}
_WINTER_MONTHS = {12, 1, 2}


def _parse_month(month_str: str | None) -> tuple[int, int] | None:
    if not month_str or len(month_str) != 7 or month_str[4] != "-":
        return None
    try:
        year, month = int(month_str[:4]), int(month_str[5:7])
        return year, month
    except ValueError:
        return None


def _months_with_current(bill: BillExtraction) -> list[HistoryMonth]:
    """History rows plus a synthetic row for the current bill, sorted oldest -> newest,
    deduplicated by month (current bill wins over a same-month history row)."""
    rows = {h.month: h for h in bill.history if h.month}
    if bill.bill_month:
        rows[bill.bill_month] = HistoryMonth(
            month=bill.bill_month,
            units_consumed=bill.units_consumed,
            amount_paid=bill.current_bill,
            paid=None,
        )
    parsed = [(r, _parse_month(r.month)) for r in rows.values()]
    parsed = [(r, p) for r, p in parsed if p is not None]
    parsed.sort(key=lambda item: item[1])
    return [r for r, _ in parsed]


def net_metering_status(bill: BillExtraction) -> dict:
    tariff = (bill.tariff or "").lower()
    net_keywords = ("net meter", "net-meter", "nm", "solar")
    if any(k in tariff for k in net_keywords):
        return {"available": True, "net_metered": True, "reason": f"tariff code '{bill.tariff}' indicates net metering"}

    has_negative_units = any((h.units_consumed or 0) < 0 for h in bill.history)
    if has_negative_units:
        return {"available": True, "net_metered": True, "reason": "negative/exported units appear in the consumption history"}

    if bill.tariff:
        return {"available": True, "net_metered": False, "reason": f"tariff code '{bill.tariff}' shows no net-metering indicator"}

    return {"available": False}


def highest_consumption_month(bill: BillExtraction) -> dict:
    months = _months_with_current(bill)
    with_units = [m for m in months if m.units_consumed is not None]
    if not with_units:
        return {"available": False}
    best = max(with_units, key=lambda m: m.units_consumed)
    return {"available": True, "month": best.month, "units": best.units_consumed, "months_considered": len(with_units)}


def fuel_adjustment(bill: BillExtraction) -> dict:
    fpa_charges = [c for c in bill.charges if c.type == "fpa"]
    if not fpa_charges:
        return {"available": False}
    total = sum(c.amount for c in fpa_charges)
    return {"available": True, "amount": total, "month": bill.bill_month}


def late_payment_surcharge(bill: BillExtraction) -> dict:
    if bill.payable_within_due_date is None or bill.payable_after_due_date is None:
        return {"available": False}
    diff = bill.payable_after_due_date - bill.payable_within_due_date
    facts = {
        "available": True,
        "surcharge_amount": diff,
        "payable_within_due_date": bill.payable_within_due_date,
        "payable_after_due_date": bill.payable_after_due_date,
        "due_date": bill.due_date,
    }
    if bill.surcharge_tiers:
        facts["tiers"] = [t.model_dump() for t in bill.surcharge_tiers]
    return facts


def year_over_year_comparison(bill: BillExtraction) -> dict:
    current = _parse_month(bill.bill_month)
    if current is None or bill.units_consumed is None:
        return {"available": False}
    target = (current[0] - 1, current[1])
    match = next((h for h in bill.history if _parse_month(h.month) == target and h.units_consumed is not None), None)
    if match is None:
        return {"available": False}
    return {
        "available": True,
        "current_month": bill.bill_month,
        "current_units": bill.units_consumed,
        "last_year_month": match.month,
        "last_year_units": match.units_consumed,
        "higher_now": bill.units_consumed > match.units_consumed,
    }


def average_vs_current(bill: BillExtraction) -> dict:
    months = _months_with_current(bill)
    with_units = [m.units_consumed for m in months if m.units_consumed is not None]
    if not with_units or bill.units_consumed is None:
        return {"available": False}
    average = sum(with_units) / len(with_units)
    return {
        "available": True,
        "average_units": round(average, 1),
        "months_considered": len(with_units),
        "current_units": bill.units_consumed,
        "above_average": bill.units_consumed > average,
    }


def summer_vs_winter(bill: BillExtraction) -> dict:
    months = _months_with_current(bill)
    summer = [m.units_consumed for m in months if (p := _parse_month(m.month)) and p[1] in _SUMMER_MONTHS and m.units_consumed is not None]
    winter = [m.units_consumed for m in months if (p := _parse_month(m.month)) and p[1] in _WINTER_MONTHS and m.units_consumed is not None]
    if not summer or not winter:
        return {"available": False}
    summer_avg = sum(summer) / len(summer)
    winter_avg = sum(winter) / len(winter)
    return {
        "available": True,
        "summer_avg_units": round(summer_avg, 1),
        "winter_avg_units": round(winter_avg, 1),
        "difference": round(summer_avg - winter_avg, 1),
        "summer_months_found": len(summer),
        "winter_months_found": len(winter),
    }


def payment_consistency(bill: BillExtraction) -> dict:
    with_paid_flag = [h for h in bill.history if h.paid is not None]
    if not with_paid_flag:
        return {"available": False}
    missed = [h.month for h in with_paid_flag if h.paid is False]
    return {
        "available": True,
        "months_considered": len(with_paid_flag),
        "all_paid": len(missed) == 0,
        "missed_months": missed,
    }


def recent_trend(bill: BillExtraction) -> dict:
    months = _months_with_current(bill)
    with_units = [m for m in months if m.units_consumed is not None]
    if len(with_units) < 3:
        return {"available": False}
    last_three = with_units[-3:]
    values = [m.units_consumed for m in last_three]
    direction = "up" if values[-1] > values[0] else "down" if values[-1] < values[0] else "flat"
    return {
        "available": True,
        "months": [m.month for m in last_three],
        "units": values,
        "direction": direction,
    }


def next_month_projection(bill: BillExtraction) -> dict:
    months = _months_with_current(bill)
    with_units = [m.units_consumed for m in months if m.units_consumed is not None]
    if len(with_units) < 3:
        return {"available": False}
    recent = with_units[-3:]
    projection = sum(recent) / len(recent)
    return {
        "available": True,
        "projected_units": round(projection, 1),
        "based_on_months": len(recent),
        "method": "average of the last 3 months with recorded consumption",
    }


def even_monthly_budget(bill: BillExtraction) -> dict:
    months = _months_with_current(bill)
    with_amount = [m.amount_paid for m in months if m.amount_paid is not None]
    if not with_amount:
        return {"available": False}
    total = sum(with_amount)
    return {
        "available": True,
        "total_amount": round(total, 2),
        "months_considered": len(with_amount),
        "monthly_budget": round(total / len(with_amount), 2),
    }


def next_bill_estimate(bill: BillExtraction) -> dict:
    months = _months_with_current(bill)
    with_units = [m for m in months if m.units_consumed is not None]
    if len(with_units) < 2 or bill.units_consumed is None or bill.current_bill is None or bill.units_consumed == 0:
        return {"available": False}
    last_month = with_units[-2]
    if last_month.units_consumed is None:
        return {"available": False}
    effective_rate = bill.current_bill / bill.units_consumed
    estimate = effective_rate * last_month.units_consumed
    return {
        "available": True,
        "last_month": last_month.month,
        "last_month_units": last_month.units_consumed,
        "effective_rate_per_unit": round(effective_rate, 2),
        "estimated_bill": round(estimate, 2),
        "method": "this month's total bill divided by this month's units, applied to last month's units",
    }


QUESTION_CALCULATORS = {
    1: net_metering_status,
    2: highest_consumption_month,
    3: fuel_adjustment,
    4: late_payment_surcharge,
    5: year_over_year_comparison,
    6: average_vs_current,
    7: summer_vs_winter,
    8: payment_consistency,
    9: recent_trend,
    10: next_month_projection,
    11: even_monthly_budget,
    12: next_bill_estimate,
}
