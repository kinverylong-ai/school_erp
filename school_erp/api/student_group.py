import frappe
from frappe import _

def validate_student_group(doc, method=None):
    """DEF-019: Prevent cross-class section conflicts (a student cannot be enrolled in two different class programs simultaneously)."""
    if doc.student_group_name and doc.students:
        ay = doc.academic_year or "2026-2027"
        for s in doc.students:
            other_groups = frappe.db.sql("""
                SELECT sg.name, sg.program 
                FROM `tabStudent Group Student` sgs
                JOIN `tabStudent Group` sg ON sgs.parent = sg.name
                WHERE sgs.student = %s 
                  AND sg.name != %s 
                  AND sg.academic_year = %s
                  AND sg.group_based_on = %s
            """, (s.student, doc.name, ay, doc.group_based_on), as_dict=True)
            
            for og in other_groups:
                if doc.program and og.program and doc.program != og.program:
                    frappe.throw(
                        _("Cross-Class Section Conflict: Student {0} ({1}) is already allocated to '{2}' in program '{3}' for academic year {4}. A student cannot be enrolled in two different class programs simultaneously.").format(
                            s.student_name, s.student, og.name, og.program, ay
                        )
                    )
