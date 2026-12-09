import frappe
from frappe.permissions import copy_perms

def apply_all():
    print("=== Step 1: Fixing Custom DocPerm & Permissions (R-1, R-2, N-2) ===")
    
    # 1. Ensure all standard DocPerm rows are synced into Custom DocPerm
    custom_doctypes = frappe.db.sql_list("SELECT DISTINCT parent FROM `tabCustom DocPerm`")
    print(f"Found {len(custom_doctypes)} DocTypes with Custom DocPerm: {custom_doctypes}")
    
    for dt in custom_doctypes:
        std_perms = frappe.get_all("DocPerm", filters={"parent": dt}, fields=["*"])
        for sp in std_perms:
            exists = frappe.db.exists("Custom DocPerm", {
                "parent": dt,
                "role": sp.role,
                "permlevel": sp.permlevel,
                "if_owner": sp.if_owner
            })
            if not exists:
                cdp = frappe.new_doc("Custom DocPerm")
                for k, v in sp.items():
                    if k not in ["name", "creation", "modified", "modified_by", "owner"]:
                        cdp.set(k, v)
                cdp.parent = dt
                cdp.parenttype = "DocType"
                cdp.parentfield = "permissions"
                cdp.insert(ignore_permissions=True)
                print(f"  [Sync] Copied DocPerm {sp.role} (lvl {sp.permlevel}) to Custom DocPerm on {dt}")

    # Explicit role grants on critical master DocTypes
    def grant_perm(doctype, role, read=1, write=0, create=0, select=1, delete=0):
        # Check Custom DocPerm
        exists = frappe.db.exists("Custom DocPerm", {"parent": doctype, "role": role, "permlevel": 0})
        if not exists:
            cdp = frappe.new_doc("Custom DocPerm")
            cdp.parent = doctype
            cdp.parenttype = "DocType"
            cdp.parentfield = "permissions"
            cdp.role = role
            cdp.permlevel = 0
            cdp.read = read
            cdp.write = write
            cdp.create = create
            cdp.select = select
            cdp.delete = delete
            cdp.export = 1
            cdp.print = 1
            cdp.insert(ignore_permissions=True)
            print(f"  [Grant] Added Custom DocPerm on {doctype} for role {role}")
        else:
            frappe.db.set_value("Custom DocPerm", exists, {
                "read": read, "write": write, "create": create, "select": select, "delete": delete
            })

    # DocTypes that were broken in R-1, R-2, N-2
    core_masters = ["Academic Year", "Academic Term", "Program", "Student Group", "School"]
    academic_roles = ["Academics User", "Instructor", "Principal", "Education Manager", "School Administrator", "Accounts User", "Accounts Manager", "Student", "Guardian"]

    for dt in core_masters:
        # Ensure Custom DocPerm is used consistently
        if not frappe.db.exists("Custom DocPerm", {"parent": dt}):
            copy_perms(dt)

        grant_perm(dt, "System Manager", 1, 1, 1, 1, 1)
        grant_perm(dt, "Education Manager", 1, 1, 1, 1, 1)
        grant_perm(dt, "Principal", 1, 1, 1, 1, 0)
        grant_perm(dt, "School Administrator", 1, 1, 1, 1, 0)
        grant_perm(dt, "Academics User", 1, 1, 1, 1, 0)
        grant_perm(dt, "Instructor", 1, 0, 0, 1, 0)
        grant_perm(dt, "Accounts User", 1, 0, 0, 1, 0)
        grant_perm(dt, "Accounts Manager", 1, 0, 0, 1, 0)
        grant_perm(dt, "Student", 1, 0, 0, 1, 0)
        grant_perm(dt, "Guardian", 1, 0, 0, 1, 0)

    # Student Attendance permissions
    grant_perm("Student Attendance", "Student", 1, 0, 0, 1, 0)
    grant_perm("Student Attendance", "Guardian", 1, 0, 0, 1, 0)
    grant_perm("Student Attendance", "Instructor", 1, 1, 1, 1, 0)
    grant_perm("Student Attendance", "Academics User", 1, 1, 1, 1, 0)
    grant_perm("Student Attendance", "Principal", 1, 1, 1, 1, 0)

    # Student Applicant permissions
    grant_perm("Student Applicant", "Principal", 1, 1, 1, 1, 0)
    grant_perm("Student Applicant", "Academics User", 1, 1, 1, 1, 0)
    grant_perm("Student Applicant", "Education Manager", 1, 1, 1, 1, 0)
    grant_perm("Student Applicant", "School Administrator", 1, 1, 1, 1, 0)

    # Payment Entry
    grant_perm("Payment Entry", "Accounts User", 1, 1, 1, 1, 0)
    grant_perm("Payment Entry", "Accounts Manager", 1, 1, 1, 1, 0)

    print("\n=== Step 2: Fixing Accountant Workspace (R-3) ===")
    acc_users = [
        "accounts@delhipublicacademy.edu.in",
        "accounts.qam@qaschool.edu.in",
        "accounts.qabe@qaschool.edu.in"
    ]
    for u in acc_users:
        if frappe.db.exists("User", u):
            frappe.db.set_value("User", u, "default_workspace", "Accounting")
            print(f"  Set default_workspace='Accounting' for {u}")

    print("\n=== Step 3: Setting User Permissions for Multi-School Scoping (N-3, N-4) ===")
    dpa_users = [
        "principal@delhipublicacademy.edu.in",
        "viceprincipal@delhipublicacademy.edu.in",
        "accounts@delhipublicacademy.edu.in",
        "teacher@delhipublicacademy.edu.in",
        "admin@delhipublicacademy.edu.in",
        "student@delhipublicacademy.edu.in",
        "parent@delhipublicacademy.edu.in",
        "qa.noor.sandhu@example.test",
        "qa.reet.gill@example.test",
        "qa.arjan.sidhu@example.test",
        "qa.jasleen.gill@example.test",
        "harleen.kaur@dpa.edu.in",
        "gurkirat.kaur@delhipublicacademy.edu.in",
        "simranjit.kaur@delhipublicacademy.edu.in",
        "harpreet.singh@delhipublicacademy.edu.in",
        "registrar@delhipublicacademy.edu.in"
    ]
    for u in dpa_users:
        if frappe.db.exists("User", u):
            if not frappe.db.exists("User Permission", {"user": u, "allow": "School", "for_value": "Delhi Public Academy"}):
                up = frappe.get_doc({
                    "doctype": "User Permission",
                    "user": u,
                    "allow": "School",
                    "for_value": "Delhi Public Academy",
                    "is_default": 1
                })
                up.insert(ignore_permissions=True)
                print(f"  Added User Permission for {u} -> Delhi Public Academy")

    print("\n=== Step 4: Backfill Admission Numbers (D-19) ===")
    # Student EDU-STU-2026-00009
    if frappe.db.exists("Student", "EDU-STU-2026-00009"):
        s9 = frappe.get_doc("Student", "EDU-STU-2026-00009")
        if not s9.admission_number:
            s9.school = "Delhi Public Academy"
            s9.school_company = "Delhi Public Academy"
            s9.admission_number = "DPA-2026-0009"
            s9.save(ignore_permissions=True)
            print(f"  Backfilled admission_number for {s9.name}: {s9.admission_number}")

    # Verify all students have admission numbers and school populated
    for stu in frappe.get_all("Student", fields=["name", "school", "school_company", "admission_number", "joining_date"]):
        doc = frappe.get_doc("Student", stu.name)
        changed = False
        if not doc.school:
            doc.school = "Delhi Public Academy"
            changed = True
        if not doc.school_company:
            doc.school_company = doc.school
            changed = True
        if not doc.admission_number:
            prefix = "QAM-" if "Moga" in doc.school else ("QABE-" if "Bathinda" in doc.school else "DPA-")
            year = (doc.joining_date or "2026-04-01").split("-")[0]
            curr_count = frappe.db.count("Student", {"admission_number": ["like", f"{prefix}%"]}) + 1
            doc.admission_number = f"{prefix}{year}-{curr_count:04d}"
            changed = True
        if changed:
            doc.save(ignore_permissions=True)
            print(f"  Updated Student {doc.name}: school={doc.school}, admission_number={doc.admission_number}")

    print("\n=== Step 5: Clean Up Stale Data on Aarav Sharma & Simranjit Kaur (D-06, Report Card) ===")
    # Aarav Sharma (EDU-STU-2026-00001)
    if frappe.db.exists("Student", "EDU-STU-2026-00001"):
        aarav = frappe.get_doc("Student", "EDU-STU-2026-00001")
        aarav.tc_working_days_total = 0
        aarav.tc_working_days_present = 0
        aarav.tc_issue_date = None
        aarav.leaving_certificate_number = None
        aarav.date_of_leaving = None
        aarav.save(ignore_permissions=True)
        print("  Cleaned stale TC data on Aarav Sharma (EDU-STU-2026-00001)")

    # Simranjit Kaur (EDU-STU-2026-00002)
    if frappe.db.exists("Student", "EDU-STU-2026-00002"):
        simran = frappe.get_doc("Student", "EDU-STU-2026-00002")
        if simran.cbse_roll_number and simran.cbse_roll_number.startswith("PSEB-"):
            simran.cbse_roll_number = "26110002"
            simran.save(ignore_permissions=True)
            print(f"  Fixed CBSE roll number for Simranjit Kaur: {simran.cbse_roll_number}")

    print("\n=== Step 6: Updating CBSE Standard Transfer Certificate Print Format (D-06) ===")
    if frappe.db.exists("Print Format", "CBSE Standard Transfer Certificate"):
        pf = frappe.get_doc("Print Format", "CBSE Standard Transfer Certificate")
        html = pf.html

        # 1. Add DRAFT watermark/banner when student is active or not withdrawn
        banner_code = """
{% if doc.enabled == 1 and not doc.date_of_leaving %}
<div class="tc-draft-banner" style="background: #fff5f5; color: #c53030; border: 2px dashed #e53e3e; text-align: center; font-size: 15px; font-weight: bold; padding: 10px; margin-bottom: 12px; letter-spacing: 2px;">
  *** DRAFT – PENDING WITHDRAWAL / NOT ISSUED ***
</div>
{% endif %}
"""
        if "tc-draft-banner" not in html:
            html = html.replace('<div class="tc-container">', '<div class="tc-container">\n' + banner_code)

        # 2. Dynamic fee dues line (Item 15)
        old_fee_block = """{% if fee_records %}
          {% if total_due <= 0 %}
            <span class="cleared-badge">ALL DUES CLEARED (NIL PENDING)</span>
          {% else %}
            <span class="pending-badge">DUES PENDING: {{ frappe.utils.fmt_money(total_due, currency='INR') }}</span>
          {% endif %}
        {% else %}
          <span class="cleared-badge">NO DUES GENERATED (NEW ADMISSION)</span>
        {% endif %}"""

        new_fee_block = """{% set fee_count = frappe.db.count("Fees", {"student": doc.name, "docstatus": 1}) %}
        {% if fee_count == 0 %}
          <span class="pending-badge">NIL (NO FEE ASSESSED)</span>
        {% elif total_due <= 0 %}
          <span class="cleared-badge">ALL DUES CLEARED (NIL PENDING)</span>
        {% else %}
          <span class="pending-badge">DUES PENDING: {{ frappe.utils.fmt_money(total_due, currency='INR') }}</span>
        {% endif %}"""

        if old_fee_block in html:
            html = html.replace(old_fee_block, new_fee_block)

        # 3. Dynamic working days & present days (Items 17 & 18)
        html = html.replace(
            "{{ doc.tc_working_days_total or att_total }} Days",
            "{{ att_total if att_total > 0 else (doc.tc_working_days_total or 0) }} Days"
        )
        html = html.replace(
            "{{ doc.tc_working_days_present or att_present }} Days",
            "{{ att_present if att_total > 0 else (doc.tc_working_days_present or 0) }} Days"
        )

        # 4. Application date not before admission date (Item 21)
        old_app_date = "{{ frappe.utils.format_date(doc.tc_issue_date or doc.custom_tc_application_date or frappe.utils.nowdate(), 'dd-mm-yyyy') }}"
        new_app_date = """{% set app_raw = doc.custom_tc_application_date or doc.date_of_leaving or doc.tc_issue_date or frappe.utils.nowdate() %}{% if doc.joining_date and app_raw < doc.joining_date %}{% set app_raw = doc.joining_date %}{% endif %}{{ frappe.utils.format_date(app_raw, 'dd-mm-yyyy') }}"""
        if old_app_date in html:
            html = html.replace(old_app_date, new_app_date)

        pf.html = html
        pf.save(ignore_permissions=True)
        print("  Updated CBSE Standard Transfer Certificate Print Format")

    print("\n=== Step 7: Updating CBSE Term Progress Report Card Print Format ===")
    if frappe.db.exists("Print Format", "CBSE Term Progress Report Card"):
        rc = frappe.get_doc("Print Format", "CBSE Term Progress Report Card")
        rchtml = rc.html

        # 1. Roll number: prevent PSEB roll on CBSE
        old_roll = "{% set roll_no = student_doc.cbse_roll_number or doc.student %}"
        new_roll = """{% set roll_no = student_doc.cbse_roll_number or student_doc.admission_number or doc.student %}
{% if board_name == 'CBSE' and roll_no.startswith('PSEB-') %}
{% set roll_no = student_doc.admission_number or doc.student %}
{% endif %}"""
        if old_roll in rchtml:
            rchtml = rchtml.replace(old_roll, new_roll)

        # 2. Dynamic column headers based on maximum_score
        old_theory_th = '<th style="width: 12%;">Theory (80)</th>'
        old_total_th = '<th style="width: 12%;">Total (100)</th>'
        new_theory_th = '<th style="width: 12%;">Theory ({{ doc.maximum_score | int if doc.maximum_score and doc.maximum_score != 100 else 80 }})</th>'
        new_total_th = '<th style="width: 12%;">Total ({{ doc.maximum_score | int if doc.maximum_score else 100 }})</th>'

        if old_theory_th in rchtml:
            rchtml = rchtml.replace(old_theory_th, new_theory_th)
        if old_total_th in rchtml:
            rchtml = rchtml.replace(old_total_th, new_total_th)

        rc.html = rchtml
        rc.save(ignore_permissions=True)
        print("  Updated CBSE Term Progress Report Card Print Format")

    print("\n=== Step 8: Clearing Frappe Caches ===")
    frappe.clear_cache()
    print("  frappe.clear_cache() executed successfully!")

if __name__ == "__main__":
    frappe.init("school.local")
    frappe.connect()
    apply_all()
    frappe.db.commit()
    print("\nAll database fixes committed successfully!")
