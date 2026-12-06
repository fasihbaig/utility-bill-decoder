from app.modules.extraction.schemas import BillExtraction

_TOLERANCE = 1.0  # PKR / units - printed bills often round sub-components by a rupee or two


def validate_bill(bill: BillExtraction) -> list[str]:
    """Flags arithmetic inconsistencies without ever changing the extracted (as-printed) values."""
    issues: list[str] = []

    if bill.previous_reading is not None and bill.current_reading is not None and bill.units_consumed is not None:
        expected = bill.current_reading - bill.previous_reading
        if abs(expected - bill.units_consumed) > _TOLERANCE:
            issues.append(
                f"units_consumed ({bill.units_consumed}) does not match "
                f"current_reading - previous_reading ({expected})"
            )

    if bill.charges and bill.total_charges is not None:
        summed = sum(c.amount for c in bill.charges)
        if abs(summed - bill.total_charges) > _TOLERANCE:
            issues.append(f"sum of charges ({summed}) does not match total_charges ({bill.total_charges})")

    if bill.taxes and bill.total_taxes is not None:
        summed = sum(t.amount for t in bill.taxes)
        if abs(summed - bill.total_taxes) > _TOLERANCE:
            issues.append(f"sum of taxes ({summed}) does not match total_taxes ({bill.total_taxes})")

    if bill.total_charges is not None and bill.total_taxes is not None and bill.current_bill is not None:
        expected_bill = bill.total_charges + bill.total_taxes
        if abs(expected_bill - bill.current_bill) > _TOLERANCE:
            issues.append(
                f"total_charges + total_taxes ({expected_bill}) does not match current_bill ({bill.current_bill})"
            )

    return issues
