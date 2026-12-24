"""Use actual ERPNext controllers without saving a business document."""

import frappe

from equipment_warranty import route
from equipment_warranty.__main__ import example


def exercise():
    request, equipment = example()
    serial = frappe.get_doc(equipment)
    for day, expected, status in (
        ("2026-03-31", "warranty", "Under Warranty"),
        ("2026-04-01", "maintenance", "Under AMC"),
        ("2026-07-01", "estimate", "Out of AMC"),
    ):
        claim = frappe.get_doc(
            request
            | {
                "complaint_date": day,
                "warranty_expiry_date": serial.warranty_expiry_date,
                "amc_expiry_date": serial.amc_expiry_date,
            }
        )
        claim.set_warranty_amc_status()
        assert claim.warranty_amc_status == status
        assert route(claim, serial).queue == expected
    print("PASS: three routing decisions agree with the ERPNext warranty controller.")


if __name__ == "__main__":
    frappe.init(site="synthetic.localhost")
    try:
        frappe.connect()
        exercise()
    finally:
        frappe.destroy()
