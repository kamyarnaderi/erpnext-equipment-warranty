"""Route a serialized equipment claim for review. No billing or database writes."""

import re
from dataclasses import dataclass
from datetime import date


class ClaimError(ValueError):
    """Invalid or inconsistent input. Messages never include document values."""


def _day(value):
    if type(value) is date:
        return value
    if isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        try:
            return date.fromisoformat(value)
        except ValueError:
            pass
    raise ClaimError("Expected an ISO calendar date.")


def _identifier(record, key):
    value = record.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ClaimError(f"Missing {key}.")
    return value


@dataclass(frozen=True)
class Decision:
    queue: str
    reason: str
    days_remaining: int | None = None


def route(claim, serial) -> Decision:
    """Compare two complete Frappe documents or mappings as of the complaint date."""
    if claim.get("doctype") != "Warranty Claim" or serial.get("doctype") != "Serial No":
        raise ClaimError("Expected Warranty Claim and Serial No.")
    if claim.get("status") not in ("Open", "Work In Progress"):
        raise ClaimError("Expected an active claim.")
    if _identifier(claim, "serial_no") != _identifier(serial, "name"):
        raise ClaimError("Serial mismatch.")
    for key in ("company", "item_code"):
        if _identifier(claim, key) != _identifier(serial, key):
            raise ClaimError(f"Inconsistent {key}.")
    customer = _identifier(claim, "customer")
    if serial.get("customer") != customer:
        return Decision("review", "confirm_ownership")
    opened = _day(claim.get("complaint_date"))
    dates = {}
    for key in ("warranty_expiry_date", "amc_expiry_date"):
        raw = serial.get(key)
        dates[key] = None if raw in (None, "") else _day(raw)
        saved = claim.get(key)
        if saved not in (None, "") and _day(saved) != dates[key]:
            return Decision("review", "conflicting_dates")
    if not any(dates.values()):
        return Decision("review", "no_coverage_dates")
    for key, queue in (
        ("warranty_expiry_date", "warranty"),
        ("amc_expiry_date", "maintenance"),
    ):
        if dates[key] and opened <= dates[key]:
            return Decision(queue, "within_term", (dates[key] - opened).days)
    return Decision("estimate", "recorded_terms_expired")


def review_claim(doc):
    """Use on the server after checking the caller's right to view the claim."""
    import frappe

    doc.check_permission("read")
    name = _identifier(doc, "serial_no")
    try:
        serial = frappe.get_doc("Serial No", name)
        serial.check_permission("read")
    except (frappe.DoesNotExistError, frappe.PermissionError):
        raise ClaimError("Serial unavailable.") from None
    return route(doc, serial)
