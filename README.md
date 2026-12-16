# school_erp

Multi-school CBSE and PSEB campus isolation application built for **Frappe 15**, **ERPNext 15**, and **Frappe Education 15**.

## Features

- **Row-level multi-campus isolation:** Enforces per-school tenant filtering across 17 `permission_query_conditions` hooks and 2 `has_permission` hooks covering `Student`, `Student Applicant`, `Student Group`, `Program Enrollment`, `Assessment Plan`, `Assessment Result`, `Student Attendance`, `Student Leave Application`, `Fees`, `Fee Structure`, `Payment Entry`, `Guardian`, `Instructor`, `Program`, `Course`, `User`, and `School Master`.
- **Multi-company Fee GL isolation (`CustomFees`):** Overrides ERPNext `Fees` ledger posting so income and concession entries route cleanly to each campus company's fee heads rather than collapsing into a single school ledger.
- **Indian K-12 compliance & school master DocTypes:** Adds `School`, `School Settings`, `School Master`, `School Hosting`, `School Subscription`, `School Cost Entry`, `School Module Access`, `Section`, `Subject`, `Master Type`, `Master Template Version`, `Platform Server`, and `Provisioning Log`, plus fields supporting PEN, APAAR, UDISE+, TC dues checks, and board-specific grading behavior.

## Requirements

- Frappe `>=15.0.0,<16.0.0`
- ERPNext `>=15.0.0,<16.0.0`
- Frappe Education `>=15.0.0,<16.0.0`
- Python `>=3.10`

## Installation

Install into an existing Frappe Bench that already has `erpnext` and `education` on `version-15`:

```bash
bench get-app https://github.com/kinverylong-ai/school_erp.git
bench --site your-site.localhost install-app school_erp
bench --site your-site.localhost migrate
```

## Configuration & Staging Caveat

- `school_erp/api/permissions.py`, `school_erp/api/fees.py`, and `school_erp/api/assessment.py` currently include reference campus defaults and fee-head mappings from a 3-campus staging setup (`DPA` CBSE, `QAM` PSEB, `QABE` CBSE). Adapt those school identifiers, role domain hints, and Chart of Accounts mappings to match your own `School` records and `Company` accounts before deploying to production.
- Multi-campus isolation relies on `User Permission` records (`allow = "School"`) alongside the app's query hooks, and carries 17 permission query hooks to test whenever upgrading Frappe or Education minor releases.

## Case Study & Architecture Notes

Detailed multi-school architecture notes and UAT results (`453/453` automated Playwright checks across a 19-student seeded 3-campus staging baseline) are documented in the [CBSE/PSEB multi-school Frappe ERP case study](https://www.gurdharam.com/blog/cbse-pseb-multi-school-frappe-erp) and [EduCore multi-school ERP specs](https://www.gurdharam.com/products/candreva).

## License

MIT. Maintained by Gurdharam Enterprise (`UDYAM-PB-03-0079744`).
