import frappe
from frappe import _

def validate_assessment_result(doc, method=None):
    """DEF-017 & N-8: Server validation rejecting out-of-range marks and duplicate results."""
    # Auto-populate school from Assessment Plan or Student
    if not doc.get("school"):
        plan_school = frappe.db.get_value("Assessment Plan", doc.assessment_plan, "school") if doc.get("assessment_plan") else None
        stu_school = frappe.db.get_value("Student", doc.student, "school") if doc.get("student") else None
        from school_erp.api.permissions import get_user_school
        doc.school = plan_school or stu_school or get_user_school(frappe.session.user) or "Delhi Public Academy"
    # N-8: Prevent duplicate Assessment Result for same student and same assessment plan
    if doc.student and doc.assessment_plan:
        existing = frappe.db.sql("""
            SELECT name FROM `tabAssessment Result`
            WHERE student = %s AND assessment_plan = %s AND docstatus != 2 AND name != %s
        """, (doc.student, doc.assessment_plan, doc.name or ""))
        if existing:
            frappe.throw(
                _("An Assessment Result ({0}) already exists for Student {1} under Assessment Plan {2}. Duplicate marks are not permitted.").format(
                    existing[0][0], doc.student_name or doc.student, doc.assessment_plan
                ),
                title=_("Duplicate Assessment Result")
            )

    if doc.details:
        for d in doc.details:
            if d.score is not None:
                if d.score < 0:
                    frappe.throw(
                        _("Score cannot be negative for criteria {0}. Entered: {1}").format(
                            d.assessment_criteria, d.score
                        )
                    )
                if d.maximum_score and d.score > d.maximum_score:
                    frappe.throw(
                        _("Score {0} exceeds maximum permissible score {1} for criteria {2}.").format(
                            d.score, d.maximum_score, d.assessment_criteria
                        )
                    )
