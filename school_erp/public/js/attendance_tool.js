// DEF-035, DEF-033 & D-11: Attendance Tool Enhancements (Date prefill, Holiday proxy, Teacher filter)
frappe.ui.form.on('Student Attendance Tool', {
    refresh: function (frm) {
        // D-11: Prefill date with today if empty
        if (!frm.doc.date) {
            frm.set_value('date', frappe.datetime.get_today());
        }

        // DEF-033: If user is teacher/instructor, default filter to their assigned courses/groups
        if (frappe.user.has_role('Instructor') && !frappe.user.has_role('System Manager')) {
            frappe.call({
                method: 'school_erp.api.student.get_current_instructor',
                callback: function (r) {
                    if (r.message) {
                        frm.set_query('student_group', function () {
                            return {
                                query: 'school_erp.api.student.get_student_groups',
                                filters: { 'instructor': r.message }
                            };
                        });
                    }
                }
            });
        }
    },

    date: function (frm) {
        if (!frm.doc.date) return;
        // D-11: Use whitelisted school_erp proxy method to avoid 403 PermissionError
        frappe.call({
            method: 'school_erp.api.student.check_is_holiday',
            args: {
                date: frm.doc.date
            },
            callback: function (r) {
                if (r.message) {
                    frappe.show_alert({
                        message: __('Selected date {0} is listed as an official School Holiday / Sunday.', [frappe.datetime.str_to_user(frm.doc.date)]),
                        indicator: 'orange'
                    }, 7);
                }
            }
        });
    }
});
