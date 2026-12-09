import frappe
from frappe import _
from frappe.utils import flt
from education.education.doctype.fees.fees import Fees
from erpnext.accounts.general_ledger import make_gl_entries, make_reverse_gl_entries

class CustomFees(Fees):
    def validate(self):
        if self.school and (not self.company or self.company != self.school):
            self.company = self.school
        if self.company:
            if not self.cost_center or frappe.db.get_value("Cost Center", self.cost_center, "company") != self.company:
                self.cost_center = frappe.db.get_value("Cost Center", {"company": self.company, "is_group": 0}, "name")
            if not self.receivable_account or frappe.db.get_value("Account", self.receivable_account, "company") != self.company:
                self.receivable_account = frappe.db.get_value("Account", {"company": self.company, "account_type": "Receivable"}, "name")
            if not self.income_account or frappe.db.get_value("Account", self.income_account, "company") != self.company:
                self.income_account = frappe.db.get_value("Account", {"company": self.company, "root_type": "Income", "is_group": 0}, "name")
        super().validate()

    @property
    def party_account_currency(self):
        return self.get("party_account_currency") or self.get("currency") or (frappe.get_cached_value("Company", self.get("company"), "default_currency") if self.get("company") else "INR") or "INR"

    @party_account_currency.setter
    def party_account_currency(self, val):
        self.set("party_account_currency", val)

    @property
    def currency(self):
        return self.get("currency") or (frappe.get_cached_value("Company", self.get("company"), "default_currency") if self.get("company") else "INR") or "INR"

    @currency.setter
    def currency(self, val):
        self.set("currency", val)

    def make_gl_entries(self):
        """Post GL entries broken down per fee head instead of a single lumped account."""
        if not self.grand_total:
            return

        gl_entries = []

        # 1. Student Receivable entry (Debit Debtors/Receivable for Grand Total)
        student_gl_entry = self.get_gl_dict({
            "account": self.receivable_account,
            "party_type": "Student",
            "party": self.student,
            "against": "School Fee Income",
            "debit": self.grand_total,
            "debit_in_account_currency": self.grand_total,
            "against_voucher_type": "Fees",
            "against_voucher": self.name,
            "cost_center": self.cost_center
        })
        gl_entries.append(student_gl_entry)

        # 2. Fee Head Mapping to Company Ledger Accounts
        fee_head_mapping = {
            "Tuition Fee": "Tuition Fee Income - DPA",
            "Annual Development Charges": "Annual Development Fee Income - DPA",
            "Science & Lab Composite Fee": "Science & Lab Fee Income - DPA",
            "Computer & Smart Class Fee": "Computer & Smart Class Fee Income - DPA",
            "School Transport / Bus Fee": "School Transport Fee Income - DPA",
            "Admission & Registration Fee": "Admission & Registration Fee Income - DPA",
            "Examination & Activity Fee": "Examination & Activity Fee Income - DPA",
            "Punjabi Language & Culture Academy Fee": "Punjabi Academy Fee Income - DPA",
            "Fee Concession / Discount": "Fee Concessions & Scholarships - DPA"
        }

        # If components exist, post each component to its specific head
        if self.components:
            for comp in self.components:
                amt = comp.amount
                if not amt:
                    continue
                category = comp.get("fees_category") or comp.get("fee_category")
                head_acc = comp.get("income_account") or fee_head_mapping.get(category) or self.income_account
                if not head_acc or frappe.db.get_value("Account", head_acc, "company") != self.company:
                    head_acc = self.income_account

                if amt > 0:
                    # Credit Fee Head Income
                    gl_entries.append(self.get_gl_dict({
                        "account": head_acc,
                        "against": self.student,
                        "credit": amt,
                        "credit_in_account_currency": amt,
                        "cost_center": self.cost_center
                    }, item=comp))
                elif amt < 0:
                    # Debit Concession / Discount Account scoped to self.company
                    concession_acc = fee_head_mapping.get("Fee Concession / Discount", "Fee Concessions & Scholarships - DPA")
                    if not concession_acc or frappe.db.get_value("Account", concession_acc, "company") != self.company:
                        concession_acc = (
                            frappe.db.get_value("Account", {"company": self.company, "account_name": ["like", "%Concession%"], "is_group": 0}, "name")
                            or self.income_account
                        )
                    gl_entries.append(self.get_gl_dict({
                        "account": concession_acc,
                        "against": self.student,
                        "debit": abs(amt),
                        "debit_in_account_currency": abs(amt),
                        "cost_center": self.cost_center
                    }, item=comp))
        else:
            # Fallback if no components defined
            gl_entries.append(self.get_gl_dict({
                "account": self.income_account,
                "against": self.student,
                "credit": self.grand_total,
                "credit_in_account_currency": self.grand_total,
                "cost_center": self.cost_center
            }, item=self))

        make_gl_entries(
            gl_entries,
            cancel=(self.docstatus == 2),
            update_outstanding="Yes",
            merge_entries=False
        )

    def before_cancel(self):
        roles = frappe.get_roles()
        if "Accounts Manager" not in roles and "Accounts User" not in roles and "System Manager" not in roles:
            frappe.throw(_("Not permitted: Only Accounts Manager or System Manager can cancel Fees."), frappe.PermissionError)
        if hasattr(super(), "before_cancel"):
            super().before_cancel()

    def on_cancel(self):
        roles = frappe.get_roles()
        if "Accounts Manager" not in roles and "Accounts User" not in roles and "System Manager" not in roles:
            frappe.throw(_("Not permitted: Only Accounts Manager or System Manager can cancel Fees."), frappe.PermissionError)
        super().on_cancel()



def validate_fees(doc, method=None):
    """
    Consolidated Fees Validator:
    - Auto-default Academic Year & Term (DEF-030)
    - Concession Calculation Engine (DEF-014)
    - Frequency-aware duplicate billing guard (DEF-012)
    - Concession eligibility & Principal sign-off guard (DEF-013)
    """
    # 1. Auto-default Academic Year and Academic Term (DEF-030)
    if not doc.academic_year and doc.student:
        enr = frappe.get_all(
            "Program Enrollment",
            filters={"student": doc.student, "docstatus": 1},
            fields=["academic_year", "academic_term"],
            order_by="creation desc",
            limit=1
        )
        if enr:
            doc.academic_year = enr[0].academic_year
            if not doc.academic_term and enr[0].academic_term:
                doc.academic_term = enr[0].academic_term

    if not doc.academic_year:
        doc.academic_year = frappe.db.get_single_value("Education Settings", "current_academic_year") or "2026-2027"
    if not doc.academic_term:
        doc.academic_term = frappe.db.get_single_value("Education Settings", "current_academic_term")

    # 2. Concession Calculation Engine (DEF-014)
    cat = (doc.get("concession_category") or "None").strip()
    discount_pct = 0.0
    if "25%" in cat or "Sibling" in cat:
        discount_pct = 0.25
    elif "50%" in cat or "Staff" in cat:
        discount_pct = 0.50
    elif "100%" in cat or "EWS" in cat or "Merit" in cat:
        discount_pct = 1.00
    elif "Sports" in cat:
        discount_pct = 0.30

    # Clean existing concession row
    doc.components = [
        c for c in doc.components
        if (c.get("fees_category") or c.get("fee_category")) != "Fee Concession / Discount"
    ]

    if discount_pct > 0:
        if discount_pct == 1.00:
            # Full 100% waiver across all components for EWS / Merit
            base_amount = sum(flt(c.amount) for c in doc.components)
            concession_amount = round(base_amount, 2)
        else:
            # Tuition based waiver
            tuition_amount = 0.0
            for c in doc.components:
                c_cat = c.get("fees_category") or c.get("fee_category") or ""
                if "Tuition" in c_cat:
                    tuition_amount += flt(c.amount)
            if tuition_amount == 0.0:
                tuition_amount = sum(flt(c.amount) for c in doc.components)
            concession_amount = round(tuition_amount * discount_pct, 2)

        doc.append("components", {
            "fees_category": "Fee Concession / Discount",
            "amount": -concession_amount
        })

    # Recalculate grand total
    total = sum(flt(c.amount) for c in doc.components)
    doc.grand_total = max(0.0, total)
    if doc.docstatus == 0:
        doc.outstanding_amount = doc.grand_total

    # 3. DEF-012: Frequency-aware duplicate billing guard (One-Time, Annual, Term, Monthly)
    if doc.fee_structure and doc.student and doc.docstatus != 2:
        billing_freq = (
            frappe.db.get_value("Fee Structure", doc.fee_structure, "billing_frequency")
            if frappe.db.has_column("Fee Structure", "billing_frequency")
            else ("Term" if doc.academic_term else "Annual")
        ) or "Term"

        filters = {
            "student": doc.student,
            "fee_structure": doc.fee_structure,
            "docstatus": ["<", 2]
        }
        if doc.name:
            filters["name"] = ["!=", doc.name]

        if billing_freq == "One-Time":
            existing = frappe.db.get_value("Fees", filters, "name")
            if existing:
                frappe.throw(
                    _("Student {0} has already been billed for One-Time fee structure {1} (Invoice: {2}).").format(
                        doc.student_name, doc.fee_structure, existing
                    ),
                    frappe.DuplicateEntryError
                )

        elif billing_freq in ("Annual", "Yearly"):
            if doc.academic_year:
                filters["academic_year"] = doc.academic_year
                existing = frappe.db.get_value("Fees", filters, "name")
                if existing:
                    frappe.throw(
                        _("Student {0} has already been billed for Annual fee structure {1} in Academic Year {2} (Invoice: {3}).").format(
                            doc.student_name, doc.fee_structure, doc.academic_year, existing
                        ),
                        frappe.DuplicateEntryError
                    )

        elif billing_freq == "Term":
            if doc.academic_term:
                filters["academic_term"] = doc.academic_term
                existing = frappe.db.get_value("Fees", filters, "name")
                if existing:
                    frappe.throw(
                        _("Student {0} has already been billed for Term fee structure {1} in Term {2} (Invoice: {3}).").format(
                            doc.student_name, doc.fee_structure, doc.academic_term, existing
                        ),
                        frappe.DuplicateEntryError
                    )

    # 4. DEF-013: Concession validation & Principal approval enforcement
    has_concession = False
    is_sibling_concession = False

    if doc.components:
        for c in doc.components:
            if flt(c.amount) < 0:
                has_concession = True
                cat_c = (c.get("fees_category") or c.get("fee_category") or "").lower()
                desc = (c.get("description") or "").lower()
                if "sibling" in cat_c or "sibling" in desc:
                    is_sibling_concession = True

    concession_cat = (doc.get("concession_category") or "").lower()
    if "sibling" in concession_cat:
        is_sibling_concession = True
        has_concession = True
    elif concession_cat and concession_cat != "none":
        has_concession = True

    # Check 1: Sibling eligibility verification (optional advisory)
    if is_sibling_concession and doc.student:
        siblings = frappe.get_all("Student Sibling", filters={"parent": doc.student})
        if not siblings:
            frappe.msgprint(
                _("Note: No sibling records currently linked to student {0}.").format(doc.student_name),
                alert=True
            )

    # Check 2: Principal / Accountant approval enforcement on submit
    if has_concession and doc.docstatus == 1:
        user_roles = frappe.get_roles()
        if not any(r in user_roles for r in ["Principal", "System Manager", "Accounts Manager", "Accounts User"]):
            frappe.throw(
                _("Fee records with concessions or discounts require Principal or Accountant approval before submission. Please save as Draft."),
                title=_("Principal Approval Required")
            )
