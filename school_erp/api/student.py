import frappe
from frappe import _

def validate_student(doc, method=None):
    """DEF-021, D-19, D-22: Student withdrawal, dues clearance enforcement, school series admission number, disabling on exit."""
    # Resolve school from doc.school, doc.school_company, applicant, or session user
    school = (
        doc.get("school")
        or doc.get("school_company")
        or (frappe.db.get_value("Student Applicant", doc.get("student_applicant"), "school") if doc.get("student_applicant") else None)
        or frappe.db.get_value("User Permission", {"user": frappe.session.user, "allow": "School"}, "for_value")
    )
    if not school:
        user = (frappe.session.user or "").lower()
        if "moga" in user or "qam" in user:
            school = "QA-School Moga"
        elif "bathinda" in user or "qabe" in user:
            school = "QA-School Bathinda East"
        else:
            school = "Delhi Public Academy"

    if not doc.get("school"):
        doc.school = school
    if not doc.get("school_company"):
        doc.school_company = school

    # D-19: Generate admission number with school prefix on creation if missing
    if not doc.get("admission_number"):
        if "Moga" in school:
            prefix = "QAM-"
        elif "Bathinda" in school:
            prefix = "QABE-"
        else:
            prefix = "DPA-"
        year = (doc.joining_date or frappe.utils.nowdate()).split("-")[0]
        curr_count = frappe.db.count("Student", {"admission_number": ["like", f"{prefix}%"]}) + 1
        doc.admission_number = f"{prefix}{year}-{curr_count:04d}"

    # Check if student is being marked as leaving or TC is being issued
    is_leaving = bool(doc.date_of_leaving or doc.leaving_certificate_number or doc.tc_issue_date)

    if is_leaving:
        # Calculate all outstanding fee dues
        fee_records = frappe.db.sql(
            "SELECT SUM(outstanding_amount) as due FROM `tabFees` WHERE student = %s AND docstatus = 1",
            doc.name,
            as_dict=True
        )
        total_due = fee_records[0].due if fee_records and fee_records[0].due else 0.0

        # Block withdrawal/TC if dues > 0 and not waived by Principal
        if total_due > 0 and not doc.flags.ignore_dues_check:
            user_roles = frappe.get_roles()
            if "Principal" not in user_roles and "System Manager" not in user_roles:
                frappe.throw(
                    _("Cannot issue Transfer Certificate: Student {0} has pending fee dues of ₹{1}. Settle dues or obtain Principal waiver before withdrawal.").format(
                        doc.student_name, total_due
                    ),
                    title=_("Dues Clearance Required")
                )

        # On confirmed withdrawal/TC issuance, automatically disable student and close enrollments (D-22)
        doc.enabled = 0
        if doc.date_of_leaving:
            # Mark Program Enrollments as Left if supported
            if frappe.db.has_column("Program Enrollment", "status"):
                frappe.db.sql(
                    "UPDATE `tabProgram Enrollment` SET status = 'Left' WHERE student = %s AND docstatus = 1",
                    doc.name
                )
            # Remove student from active student group allocations
            frappe.db.sql(
                "DELETE FROM `tabStudent Group Student` WHERE student = %s",
                doc.name
            )


def validate_student_applicant(doc, method=None):
    """D-16 & D-17: Aadhaar validation and admission stage enforcement."""
    # Ensure school is populated
    if not doc.get("school"):
        from school_erp.api.permissions import get_user_school
        doc.school = get_user_school(frappe.session.user) or "Delhi Public Academy"

    # D-16: Aadhaar Validation (exactly 12 numeric digits)
    if doc.aadhaar_number:
        aadhaar = str(doc.aadhaar_number).strip().replace(" ", "").replace("-", "")
        if not (len(aadhaar) == 12 and aadhaar.isdigit()):
            frappe.throw(
                _("Invalid Aadhaar number '{0}'. Aadhaar must be exactly 12 numeric digits.").format(doc.aadhaar_number),
                title=_("Aadhaar Validation Failed")
            )

    # D-17: Stage check and mandatory requirements prior to Approval
    if doc.application_status == "Approved":
        unverified_stages = ["Enquiry", "Campus Visit", "Application Form", "Entrance Test"]
        if doc.admission_stage in unverified_stages:
            frappe.throw(
                _("Cannot approve Student Applicant while stage is '{0}'. Verification of documents must be completed prior to admission approval.").format(
                    doc.admission_stage
                ),
                title=_("Incomplete Admission Stages")
            )
        if not doc.date_of_birth:
            frappe.throw(_("Date of Birth is mandatory before approving admission."), title=_("Missing Information"))
        if not doc.gender:
            frappe.throw(_("Gender is mandatory before approving admission."), title=_("Missing Information"))


def on_enrollment_update(doc, method=None):
    """Update applicant stage to Enrolled upon active program enrollment (D-17)."""
    if doc.student:
        applicant = frappe.db.get_value("Student", doc.student, "student_applicant")
        if applicant:
            frappe.db.set_value("Student Applicant", applicant, "admission_stage", "Enrolled")
            frappe.db.set_value("Student Applicant", applicant, "application_status", "Admitted")


@frappe.whitelist()
def check_is_holiday(holiday_list=None, date=None):
    """D-11: Whitelisted holiday check proxy without raising 403."""
    if not date:
        date = frappe.utils.today()
    
    if not holiday_list:
        from school_erp.api.permissions import get_user_school
        sch = get_user_school(frappe.session.user)
        if sch:
            comp = frappe.db.get_value("School", sch, "company")
            if comp:
                holiday_list = frappe.db.get_value("Company", comp, "default_holiday_list")
        if not holiday_list:
            holiday_list = frappe.db.get_value("Education Settings", None, "academic_term_reqd")
    
    if not holiday_list:
        hls = frappe.get_all("Holiday List", limit=1, pluck="name")
        holiday_list = hls[0] if hls else None

    if not holiday_list:
        return False

    is_hol = frappe.db.sql(
        "SELECT 1 FROM `tabHoliday` WHERE parent = %s AND holiday_date = %s",
        (holiday_list, date)
    )
    return bool(is_hol)


def get_current_school(user=None):
    """Helper to get user's assigned school."""
    if not user:
        user = frappe.session.user
    from school_erp.api.permissions import get_user_school
    return get_user_school(user)


@frappe.whitelist()
def get_current_instructor():
    user = frappe.session.user
    emp = frappe.db.get_value("Employee", {"user_id": user}, "name")
    if emp:
        inst = frappe.db.get_value("Instructor", {"employee": emp}, "name")
        if inst:
            return inst
    from school_erp.api.permissions import get_user_school
    school = get_user_school(user)
    if school:
        inst = frappe.db.get_value("Instructor", {"school": school}, "name")
        if inst:
            return inst
    return None


@frappe.whitelist()
def get_student_groups(doctype, txt, searchfield, start, page_len, filters):
    from school_erp.api.permissions import get_user_school
    school = get_user_school(frappe.session.user)
    cond = ""
    params = []
    if school:
        cond += " AND school = %s"
        params.append(school)
    if txt:
        cond += " AND (name LIKE %s OR student_group_name LIKE %s)"
        params.extend([f"%{txt}%", f"%{txt}%"])
    params.extend([int(start or 0), int(page_len or 20)])
    sql = "SELECT name, student_group_name FROM `tabStudent Group` WHERE disabled = 0 " + cond + " LIMIT %s, %s"
    return frappe.db.sql(sql, tuple(params))


def validate_program_enrollment(doc, method=None):
    """N-10 & M-1: Ensure Program Enrollment always carries school and matching academic_term."""
    school = (
        doc.get("school")
        or (frappe.db.get_value("Student", doc.student, "school") if doc.get("student") else None)
        or doc.get("school_company")
    )
    if not school:
        from school_erp.api.permissions import get_user_school
        school = get_user_school(frappe.session.user) or "Delhi Public Academy"

    if not doc.get("school"):
        doc.school = school
    if not doc.get("school_company"):
        doc.school_company = school

    if doc.get("academic_year"):
        term_year = (
            frappe.db.get_value("Academic Term", doc.academic_term, "academic_year")
            if doc.get("academic_term")
            else None
        )
        if not doc.get("academic_term") or term_year != doc.academic_year:
            enr_date = doc.get("enrollment_date")
            terms = frappe.get_all(
                "Academic Term",
                filters={"academic_year": doc.academic_year},
                fields=["name", "school", "term_start_date", "term_end_date"],
                order_by="term_start_date asc, name asc",
            )
            chosen = None
            if enr_date:
                enr_d = frappe.utils.getdate(enr_date)
                for t in terms:
                    if t.school == school and t.term_start_date and t.term_end_date:
                        if t.term_start_date <= enr_d <= t.term_end_date:
                            chosen = t.name
                            break
                if not chosen:
                    for t in terms:
                        if t.term_start_date and t.term_end_date:
                            if t.term_start_date <= enr_d <= t.term_end_date:
                                chosen = t.name
                                break
            if not chosen:
                for t in terms:
                    if t.school == school:
                        chosen = t.name
                        break
            if not chosen and terms:
                chosen = terms[0].name
            if chosen:
                doc.academic_term = chosen


def validate_student_leave_application(doc, method=None):
    """Auto-populate school on Student Leave Application."""
    if not doc.get("school"):
        stu_school = frappe.db.get_value("Student", doc.student, "school") if doc.get("student") else None
        from school_erp.api.permissions import get_user_school
        doc.school = stu_school or get_user_school(frappe.session.user) or "Delhi Public Academy"


def _patch_student_validate_user():
    """Allow Registrars/Academics Users (non-System Manager) to enroll applicants into Students without User create PermissionError."""
    try:
        from education.education.doctype.student.student import Student
        if not getattr(Student.validate_user, "_school_erp_patched", False):
            def safe_validate_user(self):
                if (
                    not frappe.db.get_single_value("Education Settings", "user_creation_skip")
                    and not frappe.db.exists("User", self.student_email_id)
                ):
                    student_user = frappe.get_doc(
                        {
                            "doctype": "User",
                            "first_name": self.first_name,
                            "last_name": self.last_name,
                            "email": self.student_email_id,
                            "gender": self.gender,
                            "send_welcome_email": 1,
                            "user_type": "Website User",
                        }
                    )
                    student_user.flags.ignore_permissions = True
                    student_user.add_roles("Student")
                    student_user.save(ignore_permissions=True)
                    self.user = student_user.name

            safe_validate_user._school_erp_patched = True
            Student.validate_user = safe_validate_user
    except Exception:
        pass


_patch_student_validate_user()
