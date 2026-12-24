import sys
import unittest
from copy import deepcopy
from datetime import date
from types import SimpleNamespace
from unittest.mock import Mock, patch

from equipment_warranty import ClaimError, Decision, review_claim, route
from equipment_warranty.__main__ import example


class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.claim, self.serial = example()

    def test_final_day_inclusive(self):
        self.assertEqual(
            route(self.claim, self.serial), Decision("warranty", "within_term", 0)
        )

    def test_maintenance_after_warranty(self):
        self.claim["complaint_date"] = date(2026, 4, 1)
        self.assertEqual(
            route(self.claim, self.serial), Decision("maintenance", "within_term", 90)
        )

    def test_expired(self):
        self.claim["complaint_date"] = "2026-07-01"
        self.assertEqual(route(self.claim, self.serial).queue, "estimate")

    def test_unknown_coverage(self):
        self.serial.update(warranty_expiry_date=None, amc_expiry_date=None)
        self.claim["warranty_amc_status"] = "Under Warranty"
        self.assertEqual(route(self.claim, self.serial).reason, "no_coverage_dates")

    def test_manual_review(self):
        for owner in (None, "Other"):
            self.serial["customer"] = owner
            self.assertEqual(route(self.claim, self.serial).reason, "confirm_ownership")

    def test_stale_copy(self):
        self.claim["amc_expiry_date"] = "2026-06-29"
        self.assertEqual(route(self.claim, self.serial).reason, "conflicting_dates")

    def test_mismatch_and_absent_identifiers(self):
        for key in ("name", "company", "item_code", "doctype"):
            for value in (None, "Other"):
                with self.subTest(key=key), self.assertRaises(ClaimError):
                    route(self.claim, self.serial | {key: value})

    def test_malformed_dates(self):
        for value in ("2025-02-29", "7/1/26", True, None):
            with self.assertRaises(ClaimError):
                route(self.claim | {"complaint_date": value}, self.serial)

    def test_closed(self):
        for state in ("Closed", "Cancelled", None):
            with self.assertRaises(ClaimError):
                route(self.claim | {"status": state}, self.serial)

    def test_no_mutation(self):
        before = deepcopy((self.claim, self.serial))
        route(self.claim, self.serial)
        self.assertEqual((self.claim, self.serial), before)

    def test_permission_and_missing_record(self):
        api = SimpleNamespace(
            get_doc=Mock(),
            DoesNotExistError=LookupError,
            PermissionError=PermissionError,
        )
        claim = Mock(get=self.claim.get)
        with patch.dict(sys.modules, frappe=api):
            for failure in (PermissionError, LookupError):
                api.get_doc.side_effect = failure
                with self.assertRaisesRegex(ClaimError, "Serial unavailable"):
                    review_claim(claim)
            api.get_doc.side_effect = None
            api.get_doc.return_value.check_permission.side_effect = PermissionError
            with self.assertRaisesRegex(ClaimError, "Serial unavailable"):
                review_claim(claim)
            claim.check_permission.assert_called_with("read")
