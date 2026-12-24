"""Reproduce the status transition with unsaved ERPNext documents."""

import sys

import erpnext
import frappe

frappe.init(site="synthetic.localhost")
try:
    frappe.connect()
    previous = frappe.get_doc(
        {
            "doctype": "Warranty Claim",
            "complaint_date": "2026-03-01",
            "warranty_expiry_date": "2026-03-31",
        }
    )
    previous.set_warranty_amc_status()
    assert previous.warranty_amc_status == "Under Warranty"
    current = frappe.get_doc(previous.as_dict())
    current._doc_before_save = previous
    current.warranty_expiry_date = None
    current.set_warranty_amc_status()
    print(
        "Frappe",
        frappe.__version__,
        "ERPNext",
        erpnext.__version__,
        sys.argv[1],
        repr(current.warranty_amc_status),
    )
    if sys.argv[1] == "before":
        assert current.warranty_amc_status == "Under Warranty"
    else:
        assert not current.warranty_amc_status
    current.warranty_amc_status = "Under AMC"
    current.set_warranty_amc_status()
    assert current.warranty_amc_status == "Under AMC"
finally:
    frappe.destroy()
