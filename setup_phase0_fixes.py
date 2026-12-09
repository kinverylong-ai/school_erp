import frappe
from frappe import _

def setup_phase0():
    if not getattr(frappe.local, "site", None):
        frappe.init("school.local")
        frappe.connect()

    print("=== 1. Workspace Decluttering (DEF-034) ===")
    workspace_role_map = {
        "Accounting": ["Accounts User", "Accounts Manager", "Auditor"],
        "Receivables": ["Accounts User", "Accounts Manager", "Auditor"],
        "Payables": ["Accounts User", "Accounts Manager", "Auditor"],
        "Financial Reports": ["Accounts User", "Accounts Manager", "Auditor"],
        "Payroll": ["HR User", "HR Manager"],
        "Salary Payout": ["HR User", "HR Manager"],
        "Tax & Benefits": ["HR User", "HR Manager"],
        "Expense Claims": ["HR User", "HR Manager"],
        "Recruitment": ["HR User", "HR Manager"],
        "Performance": ["HR User", "HR Manager"],
        "Employee Lifecycle": ["HR User", "HR Manager"],
        "Shift & Attendance": ["HR User", "HR Manager"],
        "Leaves": ["HR User", "HR Manager", "Employee"],
        "HR": ["HR User", "HR Manager"],
        "Build": ["System Manager"],
        "Integrations": ["System Manager"],
        "ERPNext Integrations": ["System Manager"],
        "ERPNext Settings": ["System Manager"],
        "Users": ["System Manager"],
        "Tools": ["System Manager", "Education Manager"],
        "Website": ["System Manager"],
        "Quality": ["System Manager"],
        "Support": ["System Manager"]
    }

    for ws_name, roles in workspace_role_map.items():
        if frappe.db.exists("Workspace", ws_name):
            ws = frappe.get_doc("Workspace", ws_name)
            ws.roles = []
            for r in roles:
                ws.append("roles", {"role": r})
            ws.save(ignore_permissions=True)
            print(f"Updated roles for Workspace: {ws_name} -> {roles}")

    print("\n=== 2. Payment Entry Data Leakage Fix (DEF-043) ===")
    # Remove custom permissions on Payment Entry for Student and Guardian if present
    custom_perms = frappe.get_all("Custom DocPerm", filters={"parent": "Payment Entry", "role": ["in", ["Student", "Guardian"]]})
    for cp in custom_perms:
        frappe.delete_doc("Custom DocPerm", cp.name, ignore_permissions=True)
        print(f"Removed unsafe Custom DocPerm: {cp.name} for Payment Entry")

    print("\n=== 3. Print Formats Updates (DEF-044 & DEF-045) ===")
    # Update Indian School Fee Receipt
    if frappe.db.exists("Print Format", "Indian School Fee Receipt"):
        pf_fee = frappe.get_doc("Print Format", "Indian School Fee Receipt")
        html = pf_fee.html
        # Correct affiliation, school code, UDISE and address
        html = html.replace("1630982", "1631245")
        html = html.replace("GT Road, Bypass, Ludhiana, Punjab — 141001 | Phone: +91 90411 72159", "Civil Lines, Model Town, Bathinda, Punjab — 151001 | Phone: +91 164 2212345")
        html = html.replace("GT Road, Near bypass, Ludhiana — 141001", "Civil Lines, Model Town, Bathinda, Punjab — 151001")
        pf_fee.html = html
        pf_fee.save(ignore_permissions=True)
        print("Updated Indian School Fee Receipt with verified Bathinda address and Affiliation 1631245")

    # Update CBSE Standard Transfer Certificate
    if frappe.db.exists("Print Format", "CBSE Standard Transfer Certificate"):
        pf_tc = frappe.get_doc("Print Format", "CBSE Standard Transfer Certificate")
        html = pf_tc.html
        html = html.replace("1630982", "1631245")
        # Ensure Book No is derived dynamically from series or leaving_certificate_number, not static '01'
        old_tc_book = "{% set tc_book_no = doc.custom_tc_book_no or '01' %}"
        new_tc_book = "{% set tc_book_no = doc.custom_tc_book_no or (('BK-' ~ doc.leaving_certificate_number.split('-')[-1]) if doc.leaving_certificate_number and '-' in doc.leaving_certificate_number else 'BK-2026/01') %}"
        html = html.replace(old_tc_book, new_tc_book)
        pf_tc.html = html
        pf_tc.save(ignore_permissions=True)
        print("Updated CBSE Standard Transfer Certificate with dynamic Book No. and Affiliation 1631245")

    # Update Official Fee Payment Receipt
    if frappe.db.exists("Print Format", "Official Fee Payment Receipt"):
        pf_pay = frappe.get_doc("Print Format", "Official Fee Payment Receipt")
        html = pf_pay.html
        html = html.replace("1630982", "1631245")
        html = html.replace("GT Road, Bypass, Ludhiana, Punjab — 141001 | Phone: +91 90411 72159", "Civil Lines, Model Town, Bathinda, Punjab — 151001 | Phone: +91 164 2212345")
        pf_pay.html = html
        pf_pay.save(ignore_permissions=True)
        print("Updated Official Fee Payment Receipt")

    print("\n=== 4. Workflow Setup: Assessment Result Approval (DEF-018) ===")
    # Ensure Role 'Principal' exists and is assigned
    if not frappe.db.exists("Role", "Principal"):
        frappe.get_doc({"doctype": "Role", "role_name": "Principal", "desk_access": 1}).insert(ignore_permissions=True)
        print("Created Role: Principal")

    # Add Principal role to principal user
    principal_user = "principal@delhipublicacademy.edu.in"
    if frappe.db.exists("User", principal_user):
        u = frappe.get_doc("User", principal_user)
        if not any(r.role == "Principal" for r in u.roles):
            u.append("roles", {"role": "Principal"})
            u.save(ignore_permissions=True)
            print(f"Assigned Role 'Principal' to {principal_user}")

    # Ensure workflow actions exist in Workflow Action Master
    actions = ["Review", "Reject", "Approve", "Submit to Principal", "Publish", "Send Back"]
    for a in actions:
        if not frappe.db.exists("Workflow Action Master", a):
            frappe.get_doc({"doctype": "Workflow Action Master", "workflow_action_name": a}).insert(ignore_permissions=True)
            print(f"Created Workflow Action Master: {a}")

    # Ensure workflow states exist
    states = ["Draft", "Submitted by Teacher", "Approved by Principal", "Published"]
    for s in states:
        if not frappe.db.exists("Workflow State", s):
            ws_doc = frappe.get_doc({
                "doctype": "Workflow State",
                "workflow_state_name": s
            })
            ws_doc.insert(ignore_permissions=True)
            print(f"Created Workflow State: {s}")

    wf_name = "Assessment Result Approval"
    if frappe.db.exists("Workflow", wf_name):
        frappe.delete_doc("Workflow", wf_name, ignore_permissions=True)

    wf = frappe.get_doc({
        "doctype": "Workflow",
        "workflow_name": wf_name,
        "document_type": "Assessment Result",
        "is_active": 1,
        "workflow_state_field": "workflow_state",
        "states": [
            {"state": "Draft", "doc_status": "0", "allow_edit": "Instructor"},
            {"state": "Submitted by Teacher", "doc_status": "0", "allow_edit": "Principal"},
            {"state": "Approved by Principal", "doc_status": "1", "allow_edit": "Principal"},
            {"state": "Published", "doc_status": "1", "allow_edit": "Principal"}
        ],
        "transitions": [
            {
                "state": "Draft",
                "action": "Submit to Principal",
                "next_state": "Submitted by Teacher",
                "allowed": "Instructor"
            },
            {
                "state": "Draft",
                "action": "Submit to Principal",
                "next_state": "Submitted by Teacher",
                "allowed": "Academics User"
            },
            {
                "state": "Draft",
                "action": "Submit to Principal",
                "next_state": "Submitted by Teacher",
                "allowed": "System Manager"
            },
            {
                "state": "Submitted by Teacher",
                "action": "Approve",
                "next_state": "Approved by Principal",
                "allowed": "Principal"
            },
            {
                "state": "Submitted by Teacher",
                "action": "Approve",
                "next_state": "Approved by Principal",
                "allowed": "Education Manager"
            },
            {
                "state": "Submitted by Teacher",
                "action": "Approve",
                "next_state": "Approved by Principal",
                "allowed": "System Manager"
            },
            {
                "state": "Submitted by Teacher",
                "action": "Send Back",
                "next_state": "Draft",
                "allowed": "Principal"
            },
            {
                "state": "Submitted by Teacher",
                "action": "Send Back",
                "next_state": "Draft",
                "allowed": "Education Manager"
            },
            {
                "state": "Approved by Principal",
                "action": "Publish",
                "next_state": "Published",
                "allowed": "Principal"
            },
            {
                "state": "Approved by Principal",
                "action": "Publish",
                "next_state": "Published",
                "allowed": "Education Manager"
            },
            {
                "state": "Approved by Principal",
                "action": "Publish",
                "next_state": "Published",
                "allowed": "System Manager"
            }
        ]
    })
    wf.insert(ignore_permissions=True)
    print(f"Created and activated Workflow: {wf_name}")

    frappe.db.commit()
    print("\n=== PHASE 0 CONFIGURATION COMPLETED SUCCESSFULLY ===")

if __name__ == "__main__":
    setup_phase0()
