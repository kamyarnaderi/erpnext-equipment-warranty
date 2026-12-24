from . import route


def example():
    shared = {
        "company": "Demo Workshop",
        "item_code": "DEMO-SCOPE",
        "customer": "Demo Lab",
    }
    claim = dict(
        shared,
        doctype="Warranty Claim",
        serial_no="UNIT-7",
        status="Open",
        complaint_date="2026-03-31",
    )
    serial = dict(
        shared,
        doctype="Serial No",
        name="UNIT-7",
        warranty_expiry_date="2026-03-31",
        amc_expiry_date="2026-06-30",
    )
    return claim, serial


def main():
    claim, serial = example()
    for day in ("2026-03-31", "2026-04-01", "2026-07-01"):
        decision = route(claim | {"complaint_date": day}, serial)
        print(day, decision.queue, decision.reason)


if __name__ == "__main__":
    main()
