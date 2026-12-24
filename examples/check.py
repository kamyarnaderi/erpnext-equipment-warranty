from equipment_warranty import route
from equipment_warranty.__main__ import example

claim, serial = example()
for changes, expected in [
    ({"warranty_expiry_date": "2026-04-15"}, "conflicting_dates"),
    ({"warranty_expiry_date": "2026-03-31"}, "within_term"),
    ({"customer": "Demo B"}, "confirm_ownership"),
]:
    result = route(claim | changes, serial)
    assert result.reason == expected
    print(result.queue, result.reason)
