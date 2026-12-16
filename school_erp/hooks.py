app_name = "school_erp"
app_title = "School ERP"
app_publisher = "Gurdharam Enterprise"
app_description = "Multi-school CBSE and PSEB isolation app for Frappe 15, ERPNext 15, and Frappe Education 15."
app_email = "kinverylong-ai@users.noreply.github.com"
app_license = "mit"

# Override DocType Classes
override_doctype_class = {
    "Fees": "school_erp.api.fees.CustomFees"
}

# DocType Client Scripts
doctype_js = {
    "Assessment Plan": "public/js/assessment_plan.js",
    "Assessment Result Tool": "public/js/assessment_result_tool.js",
    "Assessment Result": "public/js/assessment_result.js",
    "Fees": "public/js/fees.js",
    "Payment Entry": "public/js/payment_entry.js",
    "Student Attendance Tool": "public/js/attendance_tool.js",
    "Student Applicant": "public/js/student_applicant.js"
}

# Global App Includes (for tool overrides and page hooks)
app_include_js = [
    "/assets/school_erp/js/assessment_result_tool.js",
    "/assets/school_erp/js/accountant_route.js"
]

# Doc Events Hooks
doc_events = {
    "Fees": {
        "validate": "school_erp.api.fees.validate_fees"
    },
    "Assessment Result": {
        "validate": "school_erp.api.assessment.validate_assessment_result"
    },
    "Student": {
        "before_insert": "school_erp.api.student.validate_student",
        "validate": "school_erp.api.student.validate_student"
    },
    "Student Applicant": {
        "validate": "school_erp.api.student.validate_student_applicant"
    },
    "Student Group": {
        "validate": "school_erp.api.student_group.validate_student_group"
    },
    "Student Leave Application": {
        "before_insert": "school_erp.api.student.validate_student_leave_application",
        "validate": "school_erp.api.student.validate_student_leave_application"
    },
    "Program Enrollment": {
        "before_insert": "school_erp.api.student.validate_program_enrollment",
        "validate": "school_erp.api.student.validate_program_enrollment",
        "on_submit": "school_erp.api.student.on_enrollment_update",
        "on_update": "school_erp.api.student.on_enrollment_update"
    }
}

# Permission Query Conditions
permission_query_conditions = {
    "Payment Entry": "school_erp.api.permissions.payment_entry_query",
    "Student Attendance": "school_erp.api.permissions.student_attendance_query",
    "Student Leave Application": "school_erp.api.permissions.student_leave_application_query",
    "Assessment Result": "school_erp.api.permissions.assessment_result_query",
    "Assessment Plan": "school_erp.api.permissions.assessment_plan_query",
    "Guardian": "school_erp.api.permissions.guardian_query",
    "User": "school_erp.api.permissions.user_query",
    "Student Applicant": "school_erp.api.permissions.student_applicant_query",
    "Student Group": "school_erp.api.permissions.student_group_query",
    "Program Enrollment": "school_erp.api.permissions.program_enrollment_query",
    "Instructor": "school_erp.api.permissions.instructor_query",
    "School Master": "school_erp.api.permissions.school_master_query",
    "Student": "school_erp.api.permissions.student_query",
    "Fees": "school_erp.api.permissions.fees_query",
    "Fee Structure": "school_erp.api.permissions.fee_structure_query",
    "Program": "school_erp.api.permissions.program_query",
    "Course": "school_erp.api.permissions.course_query"
}

# DocType List Client Scripts
doctype_list_js = {
    "Fees": "public/js/fees_list.js"
}

# Boot Session Hook
boot_session = "school_erp.api.permissions.boot_session"

on_login = "school_erp.api.permissions.on_login"

has_permission = {
    "Payment Entry": "school_erp.api.permissions.has_payment_entry_permission",
    "Fees": "school_erp.api.permissions.has_fees_permission"
}
