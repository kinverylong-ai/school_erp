import frappe

def get_user_school(user=None):
    """Retrieve the school assigned to this user via User Permission or email domain."""
    if not user:
        user = frappe.session.user

    # 1. Direct User Permission
    sch = frappe.db.get_value("User Permission", {"user": user, "allow": "School"}, "for_value")
    if sch:
        return sch

    # 2. Email domain / username mapping
    u_lower = (user or "").lower()
    if "qam" in u_lower or "moga" in u_lower:
        return "QA-School Moga"
    elif "qabe" in u_lower or "bathinda" in u_lower:
        return "QA-School Bathinda East"
    elif ("delhipublicacademy" in u_lower or "dpa" in u_lower
          or u_lower in [
              "admin@delhipublicacademy.edu.in",
              "principal@delhipublicacademy.edu.in",
              "accounts@delhipublicacademy.edu.in",
              "teacher@delhipublicacademy.edu.in",
              "viceprincipal@delhipublicacademy.edu.in",
              "student@delhipublicacademy.edu.in",
              "parent@delhipublicacademy.edu.in"
          ]):
        return "Delhi Public Academy"

    # 3. Check if user is linked to a Student or Guardian
    stu = frappe.db.get_value("Student", {"student_email_id": user}, ["school", "school_company"], as_dict=True) or \
          frappe.db.get_value("Student", {"user": user}, ["school", "school_company"], as_dict=True)
    if stu:
        return stu.school or stu.school_company or "Delhi Public Academy"

    grd = frappe.db.get_value("Guardian", {"email_address": user}, "name")
    if grd:
        first_child = frappe.db.get_value("Student Guardian", {"guardian": grd}, "parent")
        if first_child:
            stu_sch = frappe.db.get_value("Student", first_child, "school") or frappe.db.get_value("Student", first_child, "school_company")
            if stu_sch:
                return stu_sch

    return "Delhi Public Academy"


def payment_entry_query(user=None):
    """DEF-043, R3-2 & R5-1: Scoped Payment Entry queries for families and staff."""
    if not user:
        user = frappe.session.user

    if user == "Administrator":
        return ""

    roles = frappe.get_roles(user)
    if "Student" in roles:
        student_id = (
            frappe.db.get_value("Student", {"student_email_id": user}, "name")
            or frappe.db.get_value("Student", {"user": user}, "name")
        )
        if student_id:
            return f"(`tabPayment Entry`.party_type = 'Student' AND `tabPayment Entry`.party = {frappe.db.escape(student_id)})"
        return "1=0"

    if "Guardian" in roles:
        guardian_id = frappe.db.get_value("Guardian", {"email_address": user}, "name")
        if guardian_id:
            children = frappe.get_all("Student Guardian", filters={"guardian": guardian_id}, pluck="parent")
            if children:
                escaped = ", ".join(frappe.db.escape(c) for c in children)
                return f"(`tabPayment Entry`.party_type = 'Student' AND `tabPayment Entry`.party IN ({escaped}))"
        return "1=0"

    # Multi-school staff scoping
    user_school = get_user_school(user)
    if user_school:
        return f"(`tabPayment Entry`.company = {frappe.db.escape(user_school)} OR `tabPayment Entry`.school = {frappe.db.escape(user_school)})"

    return ""


def assessment_result_query(user=None):
    """DEF-018, R3-1, R5-1 & R5-2: Scoped Assessment Results for families and school staff."""
    if not user:
        user = frappe.session.user

    if user == "Administrator":
        return ""

    roles = frappe.get_roles(user)
    if "Student" in roles:
        student_id = (
            frappe.db.get_value("Student", {"student_email_id": user}, "name")
            or frappe.db.get_value("Student", {"user": user}, "name")
        )
        if student_id:
            return f"(`tabAssessment Result`.docstatus = 1 AND `tabAssessment Result`.workflow_state = 'Published' AND `tabAssessment Result`.student = {frappe.db.escape(student_id)})"
        return "1=0"

    if "Guardian" in roles:
        guardian_id = frappe.db.get_value("Guardian", {"email_address": user}, "name")
        if guardian_id:
            children = frappe.get_all("Student Guardian", filters={"guardian": guardian_id}, pluck="parent")
            if children:
                escaped = ", ".join(frappe.db.escape(c) for c in children)
                return f"(`tabAssessment Result`.docstatus = 1 AND `tabAssessment Result`.workflow_state = 'Published' AND `tabAssessment Result`.student IN ({escaped}))"
        return "1=0"

    # Multi-school staff scoping
    user_school = get_user_school(user)
    if user_school:
        return f"(`tabAssessment Result`.school = {frappe.db.escape(user_school)})"

    return ""


def assessment_plan_query(user=None):
    """Multi-school scoping for Assessment Plan."""
    if not user:
        user = frappe.session.user

    if user == "Administrator":
        return ""

    user_school = get_user_school(user)
    if user_school:
        return f"(`tabAssessment Plan`.school = {frappe.db.escape(user_school)} OR `tabAssessment Plan`.school IS NULL OR `tabAssessment Plan`.school = '')"

    return ""


def course_query(user=None):
    """Multi-school scoping for Course."""
    if not user:
        user = frappe.session.user

    if user == "Administrator":
        return ""

    user_school = get_user_school(user)
    if user_school:
        return f"(`tabCourse`.school = {frappe.db.escape(user_school)} OR `tabCourse`.school IS NULL OR `tabCourse`.school = '')"

    return ""


def student_attendance_query(user=None):
    """R5-1, D-09: Scoped Student Attendance queries for families and staff."""
    if not user:
        user = frappe.session.user

    if user == "Administrator":
        return ""

    roles = frappe.get_roles(user)
    if "Student" in roles:
        student_id = (
            frappe.db.get_value("Student", {"student_email_id": user}, "name")
            or frappe.db.get_value("Student", {"user": user}, "name")
        )
        if student_id:
            return f"(`tabStudent Attendance`.student = {frappe.db.escape(student_id)})"
        return "1=0"

    if "Guardian" in roles:
        guardian_id = frappe.db.get_value("Guardian", {"email_address": user}, "name")
        if guardian_id:
            children = frappe.get_all("Student Guardian", filters={"guardian": guardian_id}, pluck="parent")
            if children:
                escaped = ", ".join(frappe.db.escape(c) for c in children)
                return f"(`tabStudent Attendance`.student IN ({escaped}))"
        return "1=0"

    # Multi-school staff scoping
    user_school = get_user_school(user)
    if user_school:
        return f"(`tabStudent Attendance`.school = {frappe.db.escape(user_school)} OR (`tabStudent Attendance`.school IS NULL AND `tabStudent Attendance`.school_company = {frappe.db.escape(user_school)}))"

    return ""


def guardian_query(user=None):
    """R5-3 & D-13: Scoped Guardian queries to prevent cross-parent leakage."""
    if not user:
        user = frappe.session.user

    if user == "Administrator":
        return ""

    roles = frappe.get_roles(user)
    if "Guardian" in roles:
        guardian_id = frappe.db.get_value("Guardian", {"email_address": user}, "name")
        if guardian_id:
            return f"(`tabGuardian`.name = {frappe.db.escape(guardian_id)})"
        return "1=0"

    if "Student" in roles:
        student_id = (
            frappe.db.get_value("Student", {"student_email_id": user}, "name")
            or frappe.db.get_value("Student", {"user": user}, "name")
        )
        if student_id:
            guardians = frappe.get_all("Student Guardian", filters={"parent": student_id}, pluck="guardian")
            if guardians:
                escaped = ", ".join(frappe.db.escape(g) for g in guardians)
                return f"(`tabGuardian`.name IN ({escaped}))"
        return "1=0"
    # N-7: Class Teacher scoping: only guardians of students in teacher's assigned groups
    if "Instructor" in roles and not any(r in roles for r in ["Education Manager", "Principal", "School Administrator", "School Admin"]):
        emp = frappe.db.get_value("Employee", {"user_id": user}, "name")
        instructor = frappe.db.get_value("Instructor", {"employee": emp}, "name") if emp else None
        if not instructor:
            full_name = frappe.db.get_value("User", user, "full_name")
            if full_name:
                instructor = (
                    frappe.db.get_value("Instructor", {"instructor_name": full_name}, "name")
                    or frappe.db.get_value("Instructor", {"name": full_name}, "name")
                )
        if instructor:
            groups = frappe.get_all("Student Group Instructor", filters={"instructor": instructor}, pluck="parent")
            if groups:
                students = frappe.get_all("Student Group Student", filters={"parent": ["in", groups], "active": 1}, pluck="student")
                if students:
                    guardians = frappe.get_all("Student Guardian", filters={"parent": ["in", students]}, pluck="guardian")
                    if guardians:
                        escaped = ", ".join(frappe.db.escape(g) for g in guardians)
                        return f"(`tabGuardian`.name IN ({escaped}))"
        return "1=0"



    # Multi-school staff scoping
    user_school = get_user_school(user)
    if user_school:
        return f"(`tabGuardian`.school = {frappe.db.escape(user_school)} OR `tabGuardian`.school IS NULL OR `tabGuardian`.school = '')"

    return ""


def user_query(user=None):
    """D-13 & N-3: Scoped User queries to prevent privacy leaks and exclude Administrator."""
    if not user:
        user = frappe.session.user

    if user == "Administrator":
        return ""

    roles = frappe.get_roles(user)
    if "Student" in roles or "Guardian" in roles:
        return f"(`tabUser`.name = {frappe.db.escape(user)})"

    # Restrict Accountants and Registrars from browsing staff user list
    if any(r in roles for r in ["Accounts User", "Academics User"]) and not any(r in roles for r in ["System Manager", "School Administrator", "Principal", "HR Manager"]):
        return f"(`tabUser`.name = {frappe.db.escape(user)})"

    # Exclude Administrator and Guest for all non-Administrator users (N-3)
    base_filter = "(`tabUser`.name != 'Administrator' AND `tabUser`.name != 'Guest')"

    user_school = get_user_school(user)
    if user_school:
        school_users = set(frappe.get_all(
            "User Permission",
            filters={"allow": "School", "for_value": user_school},
            pluck="user"
        ))
        # Add school domain users
        if "Moga" in user_school:
            dom_users = frappe.db.sql_list("SELECT name FROM `tabUser` WHERE email LIKE %s OR email LIKE %s", ("%qam%", "%moga%"))
            school_users.update(dom_users)
        elif "Bathinda" in user_school:
            dom_users = frappe.db.sql_list("SELECT name FROM `tabUser` WHERE email LIKE %s OR email LIKE %s", ("%qabe%", "%bathinda%"))
            school_users.update(dom_users)
        else:
            dom_users = frappe.db.sql_list("SELECT name FROM `tabUser` WHERE email LIKE %s OR email LIKE %s OR email LIKE %s OR email LIKE %s OR email LIKE %s OR email LIKE %s", ("%delhipublicacademy%", "%@dpa%", "%qa.noor%", "%qa.reet%", "%qa.arjan%", "%qa.jasleen%"))
            school_users.update(dom_users)
            
        stu_users = frappe.db.sql_list("SELECT student_email_id FROM `tabStudent` WHERE (school = %s OR school_company = %s) AND student_email_id IS NOT NULL AND student_email_id != ''", (user_school, user_school))
        school_users.update(stu_users)


        school_users.add(user)
        school_users.discard("Administrator")
        school_users.discard("Guest")

        if school_users:
            escaped = ", ".join(frappe.db.escape(u) for u in school_users)
            return f"{base_filter} AND (`tabUser`.name IN ({escaped}))"

    return base_filter


def student_applicant_query(user=None):
    """D-12: Multi-school scoping for Student Applicant."""
    if not user:
        user = frappe.session.user

    if user == "Administrator":
        return ""

    user_school = get_user_school(user)
    if user_school:
        return f"(`tabStudent Applicant`.school = {frappe.db.escape(user_school)})"

    return ""


def student_group_query(user=None):
    """D-12, N-4 & N-5: Multi-school scoping for Student Group."""
    if not user:
        user = frappe.session.user

    if user == "Administrator":
        return ""

    roles = frappe.get_roles(user)
    if "Student" in roles:
        student_id = (
            frappe.db.get_value("Student", {"student_email_id": user}, "name")
            or frappe.db.get_value("Student", {"user": user}, "name")
        )
        if student_id:
            groups = frappe.get_all("Student Group Student", filters={"student": student_id, "active": 1}, pluck="parent")
            if groups:
                escaped = ", ".join(frappe.db.escape(g) for g in groups)
                return f"(`tabStudent Group`.name IN ({escaped}))"

    if "Guardian" in roles:
        guardian_id = frappe.db.get_value("Guardian", {"email_address": user}, "name")
        if guardian_id:
            children = frappe.get_all("Student Guardian", filters={"guardian": guardian_id}, pluck="parent")
            if children:
                groups = frappe.get_all("Student Group Student", filters={"student": ["in", children], "active": 1}, pluck="parent")
                if groups:
                    escaped = ", ".join(frappe.db.escape(g) for g in groups)
                    return f"(`tabStudent Group`.name IN ({escaped}))"

    user_school = get_user_school(user)
    if user_school:
        return f"(`tabStudent Group`.school = {frappe.db.escape(user_school)} OR (`tabStudent Group`.school IS NULL AND `tabStudent Group`.school_company = {frappe.db.escape(user_school)}))"

    return ""


def program_enrollment_query(user=None):
    """D-12: Multi-school scoping for Program Enrollment."""
    if not user:
        user = frappe.session.user

    if user == "Administrator":
        return ""

    roles = frappe.get_roles(user)
    if "Student" in roles:
        student_id = (
            frappe.db.get_value("Student", {"student_email_id": user}, "name")
            or frappe.db.get_value("Student", {"user": user}, "name")
        )
        if student_id:
            return f"(`tabProgram Enrollment`.student = {frappe.db.escape(student_id)})"
        return "1=0"

    if "Guardian" in roles:
        guardian_id = frappe.db.get_value("Guardian", {"email_address": user}, "name")
        if guardian_id:
            children = frappe.get_all("Student Guardian", filters={"guardian": guardian_id}, pluck="parent")
            if children:
                escaped = ", ".join(frappe.db.escape(c) for c in children)
                return f"(`tabProgram Enrollment`.student IN ({escaped}))"
        return "1=0"

    user_school = get_user_school(user)
    if user_school:
        return f"(`tabProgram Enrollment`.school = {frappe.db.escape(user_school)} OR (`tabProgram Enrollment`.school IS NULL AND `tabProgram Enrollment`.school_company = {frappe.db.escape(user_school)}))"

    return ""


def instructor_query(user=None):
    """D-12: Multi-school scoping for Instructor."""
    if not user:
        user = frappe.session.user

    if user == "Administrator":
        return ""

    user_school = get_user_school(user)
    if user_school:
        return f"(`tabInstructor`.school = {frappe.db.escape(user_school)})"

    return ""


def school_master_query(user=None):
    """R6-2: Allow schools to inherit global masters (school is blank) OR school-specific masters."""
    if not user:
        user = frappe.session.user

    if user == "Administrator":
        return ""

    user_school = get_user_school(user)
    if user_school:
        return f"(`tabSchool Master`.school IS NULL OR `tabSchool Master`.school = '' OR `tabSchool Master`.school = {frappe.db.escape(user_school)})"

    return ""


def student_query(user=None):
    """N-4: Multi-school scoping for Student list view and links."""
    if not user:
        user = frappe.session.user

    if user == "Administrator":
        return ""

    roles = frappe.get_roles(user)
    if "Student" in roles:
        return f"(`tabStudent`.student_email_id = {frappe.db.escape(user)} OR `tabStudent`.user = {frappe.db.escape(user)})"

    if "Guardian" in roles:
        guardian_id = frappe.db.get_value("Guardian", {"email_address": user}, "name")
        if guardian_id:
            children = frappe.get_all("Student Guardian", filters={"guardian": guardian_id}, pluck="parent")
            if children:
                escaped = ", ".join(frappe.db.escape(c) for c in children)
                return f"(`tabStudent`.name IN ({escaped}))"
        return "1=0"

    user_school = get_user_school(user)
    if user_school:
        return f"(`tabStudent`.school = {frappe.db.escape(user_school)} OR (`tabStudent`.school IS NULL AND `tabStudent`.school_company = {frappe.db.escape(user_school)}))"

    return ""


def fees_query(user=None):
    """N-4: Multi-school scoping for Fees."""
    if not user:
        user = frappe.session.user

    if user == "Administrator":
        return ""

    roles = frappe.get_roles(user)
    if "Student" in roles:
        student_id = (
            frappe.db.get_value("Student", {"student_email_id": user}, "name")
            or frappe.db.get_value("Student", {"user": user}, "name")
        )
        if student_id:
            return f"(`tabFees`.student = {frappe.db.escape(student_id)})"
        return "1=0"

    if "Guardian" in roles:
        guardian_id = frappe.db.get_value("Guardian", {"email_address": user}, "name")
        if guardian_id:
            children = frappe.get_all("Student Guardian", filters={"guardian": guardian_id}, pluck="parent")
            if children:
                escaped = ", ".join(frappe.db.escape(c) for c in children)
                return f"(`tabFees`.student IN ({escaped}))"
        return "1=0"

    user_school = get_user_school(user)
    if user_school:
        return f"(`tabFees`.school = {frappe.db.escape(user_school)} OR (`tabFees`.school IS NULL AND `tabFees`.company = {frappe.db.escape(user_school)}))"

    return ""


def fee_structure_query(user=None):
    """N-4: Multi-school scoping for Fee Structure."""
    if not user:
        user = frappe.session.user

    if user == "Administrator":
        return ""

    user_school = get_user_school(user)
    if user_school:
        return f"(`tabFee Structure`.school = {frappe.db.escape(user_school)} OR (`tabFee Structure`.school IS NULL AND `tabFee Structure`.company = {frappe.db.escape(user_school)}))"

    return ""


def program_query(user=None):
    """N-4 & N-5: Multi-school scoping for Program."""
    if not user:
        user = frappe.session.user

    if user == "Administrator":
        return ""

    user_school = get_user_school(user)
    if user_school:
        return f"(`tabProgram`.school = {frappe.db.escape(user_school)} OR `tabProgram`.school IS NULL OR `tabProgram`.school = '')"

    return ""


def boot_session(bootinfo):
    try:
        import school_erp.api.student  # ensure Student.validate_user permission patch loads
    except Exception:
        pass
    roles = frappe.get_roles()
    if ("Accounts User" in roles or "Accounts Manager" in roles) and "System Manager" not in roles:
        bootinfo.home_page = "/app/fees"


def on_login(login_manager):
    roles = frappe.get_roles(login_manager.user)
    if ("Accounts User" in roles or "Accounts Manager" in roles) and "System Manager" not in roles:
        frappe.cache.hset("redirect_after_login", login_manager.user, "/app/fees")
        frappe.local.response["home_page"] = "/app/fees"
        frappe.local.response["redirect_to"] = "/app/fees"


def has_payment_entry_permission(doc, ptype="read", user=None):
    if not user:
        user = frappe.session.user
    if user == "Administrator":
        return True
    roles = frappe.get_roles(user)
    if any(r in roles for r in ["System Manager"]):
        return True
    user_school = get_user_school(user)
    if user_school:
        doc_co = getattr(doc, "company", None)
        doc_sch = getattr(doc, "school", None)
        if doc_co and doc_co != user_school:
            return False
        if doc_sch and doc_sch != user_school:
            return False
    return True


def has_fees_permission(doc, ptype="read", user=None):
    if not user:
        user = frappe.session.user
    if user == "Administrator":
        return True
    roles = frappe.get_roles(user)
    if any(r in roles for r in ["System Manager"]):
        return True
    user_school = get_user_school(user)
    if user_school:
        doc_sch = getattr(doc, "school", None)
        doc_co = getattr(doc, "company", None)
        if doc_sch and doc_sch != user_school:
            return False
        if doc_co and doc_co != user_school:
            return False
    return True


def student_leave_application_query(user=None):
    """Multi-school scoping for Student Leave Application."""
    if not user:
        user = frappe.session.user
    if user == "Administrator":
        return ""
    roles = frappe.get_roles(user)
    if "Student" in roles:
        student_id = (
            frappe.db.get_value("Student", {"student_email_id": user}, "name")
            or frappe.db.get_value("Student", {"user": user}, "name")
        )
        if student_id:
            return f"(`tabStudent Leave Application`.student = {frappe.db.escape(student_id)})"
        return "1=0"
    if "Guardian" in roles:
        guardian_id = frappe.db.get_value("Guardian", {"email_address": user}, "name")
        if guardian_id:
            children = frappe.get_all("Student Guardian", filters={"guardian": guardian_id}, pluck="parent")
            if children:
                escaped = ", ".join(frappe.db.escape(c) for c in children)
                return f"(`tabStudent Leave Application`.student IN ({escaped}))"
        return "1=0"
    user_school = get_user_school(user)
    if user_school:
        return f"(`tabStudent Leave Application`.school = {frappe.db.escape(user_school)})"
    return ""
