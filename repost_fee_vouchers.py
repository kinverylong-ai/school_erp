import frappe
from erpnext.accounts.general_ledger import make_reverse_gl_entries

def repost_all_fees():
    frappe.init("erpnext-production-5a2b.up.railway.app")
    frappe.connect()

    vouchers = [
        "EDU-FEE-2026-00001",
        "EDU-FEE-2026-00002",
        "EDU-FEE-2026-00003",
        "EDU-FEE-2026-00004",
        "EDU-FEE-2026-00005",
        "EDU-FEE-2026-00006"
    ]

    repost_summary = []

    for v_name in vouchers:
        doc = frappe.get_doc("Fees", v_name)
        if doc.docstatus != 1:
            print(f"Skipping {v_name} as docstatus is {doc.docstatus}")
            continue

        print(f"\n--- Reposting {v_name} for student {doc.student} (Grand Total: {doc.grand_total}) ---")
        
        # 1. Reverse old GL entries via ERPNext reverse GL utility
        make_reverse_gl_entries(voucher_type="Fees", voucher_no=doc.name)
        
        # 2. Post new decomposed GL entries via CustomFees controller
        doc.make_gl_entries()
        
        # 3. Commit per voucher
        frappe.db.commit()

        # 4. Fetch new active GL entries
        new_gles = frappe.get_all(
            "GL Entry",
            filters={"voucher_no": v_name, "is_cancelled": 0},
            fields=["name", "account", "debit", "credit", "posting_date"]
        )

        repost_summary.append({
            "voucher": v_name,
            "student": doc.student,
            "grand_total": doc.grand_total,
            "outstanding": doc.outstanding_amount,
            "gl_entries": new_gles
        })
        print(f"Successfully reposted {v_name}. New active GL entries: {len(new_gles)}")
        for g in new_gles:
            print(f"  {g.account}: Debit={g.debit}, Credit={g.credit}")

    print("\n=== REPOST COMPLETE ===")
    return repost_summary

if __name__ == "__main__":
    repost_all_fees()
