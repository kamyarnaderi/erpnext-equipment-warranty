# ERPNext Equipment Warranty

[راهنمای فارسی](docs/fa.md) · [MIT](LICENSE) · [Test runs](https://github.com/kamyarnaderi/erpnext-equipment-warranty/actions)

A repair request arrives on the last day of a warranty. Service staff open the case the next morning. Which queue should see it?

This Python library routes an active ERPNext Warranty Claim against its Serial No using the **complaint date**. It compares identifiers and checks copied dates before routing. The decision contains a queue, a reason and, when covered, days remaining.

| Example | Queue |
| --- | --- |
| Complaint on the warranty expiry date | Warranty, zero days left |
| Warranty ended but an annual maintenance contract still applies | Maintenance |
| All recorded terms ended | Estimate for review |
| Missing dates, disputed ownership or conflicting expiry dates | Manual review |

## Try disputed coverage

Compare a claim with conflicting expiry dates, a corrected claim and a different owner.

| Component | Tested environment |
| --- | --- |
| Runtime | Python 3.10+ · CI on 3.10 and 3.13 |
| Integration | ERPNext v16 in `frappe/erpnext:v16.64.1` |

Run the [example](examples/check.py) from the repository root inside a fresh virtual environment. It uses only generated inputs.

```sh
python -m pip install .
python -m examples.check
```

[Contribution guide](CONTRIBUTING.md) · [Roadmap](#roadmap) · [Test runs](https://github.com/kamyarnaderi/erpnext-equipment-warranty/actions) · [Give feedback](https://github.com/kamyarnaderi/erpnext-equipment-warranty/issues/new?template=feedback.md)

## Try a synthetic handoff

From the repository root with Python 3.10 or later, run the following commands. The demo has no network or third-party dependencies.

```sh
python -m equipment_warranty
python -m unittest discover -s tests -v
```

```text
2026-03-31 warranty within_term
2026-04-01 maintenance within_term
2026-07-01 estimate recorded_terms_expired
```

## Use in a server-side workflow

Install the wheel into a development environment. For complete, trusted mappings use `route(claim, serial)`. For an existing saved claim, load the document on the server and call the adapter in the current user's session.

```python
import frappe
from equipment_warranty import review_claim


def decide(saved_claim_name):
    claim = frappe.get_doc("Warranty Claim", saved_claim_name)
    return review_claim(claim)
```

The adapter checks read permission on both documents. Incorrect serial, company or item links and malformed inputs raise `ClaimError`. A conflicting customer needs review because ownership can change. Coverage dates come from the serial record. Missing start dates, exclusions, labor rates and contract interpretation are outside this model. An estimate is a routing suggestion. No writes, repairs, invoices or financial approvals are performed.

## Reproduce the site checks

With Docker and OpenSSL, run `bash integration/run.sh`. A new ERPNext v16 site exercises the unsaved Serial No and Warranty Claim controllers on three dates. The script publishes no ports and removes its own containers. No customer site is required.

For maintainers, `bash integration/run.sh --check-upstream` also uses Git to test a [proposed status fix](https://github.com/kamyarnaderi/erpnext/commit/9801e28b015b44be76083820d21f55007134ee4a). It runs a separate probe before and after applying the pinned controller diff inside the disposable container. The library itself runs against unmodified ERPNext.

## Contribute

Send an invented claim, serial and expected queue as a unit test. Keep actual serial numbers, contracts, names, tickets and screenshots out of public reports.

## Roadmap

- [ ] Add a leap-day example for a warranty ending on February 29.
- [ ] Test the read adapter under a restricted service role on a disposable site.

These are proposed changes. Please discuss scope in an issue before starting a larger change.
