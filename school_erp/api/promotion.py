import frappe
from frappe import _
from education.education.doctype.program_enrollment_tool.program_enrollment_tool import ProgramEnrollmentTool

def patch_program_enrollment_tool():
    """DEF-020: Ensure promotion enrollments are submitted and validated."""
    def custom_enroll_students(self):
        total = len(self.students)
        enrolled_count = 0
        for i, stud in enumerate(self.students):
            frappe.publish_realtime(
                "program_enrollment_tool",
                dict(progress=[i + 1, total]),
                user=frappe.session.user,
            )
            if stud.student:
                # Disallow disabled / withdrawn students from being promoted
                if frappe.db.get_value("Student", stud.student, "enabled") == 0:
                    continue

                prog_enrollment = frappe.new_doc("Program Enrollment")
                prog_enrollment.student = stud.student
                prog_enrollment.student_name = stud.student_name
                prog_enrollment.student_category = stud.student_category
                prog_enrollment.program = self.new_program
                prog_enrollment.academic_year = self.new_academic_year
                prog_enrollment.academic_term = self.new_academic_term
                prog_enrollment.student_batch_name = (
                    stud.student_batch_name
                    if stud.student_batch_name
                    else self.new_student_batch
                )
                prog_enrollment.enrollment_date = self.enrollment_date
                prog_enrollment.save()
                prog_enrollment.submit()
                enrolled_count += 1

            elif stud.student_applicant:
                from education.education.api import enroll_student
                prog_enrollment = enroll_student(stud.student_applicant)
                prog_enrollment.academic_year = self.academic_year
                prog_enrollment.academic_term = self.academic_term
                prog_enrollment.student_batch_name = (
                    stud.student_batch_name
                    if stud.student_batch_name
                    else self.new_student_batch
                )
                prog_enrollment.save()
                prog_enrollment.submit()
                enrolled_count += 1

        frappe.msgprint(_("{0} Students have been enrolled and submitted.").format(enrolled_count))

    ProgramEnrollmentTool.enroll_students = custom_enroll_students

# Auto-execute patch on import
patch_program_enrollment_tool()
