frappe.ui.form.on('Student Applicant', {
    refresh: function(frm) {
        frm.doc.__saved_application_status = frm.doc.application_status;
        
        // Override the custom Actions -> Approve button with pre-validation
        if (!frm.is_new() && (frm.doc.application_status === 'Applied' || frm.doc.application_status === 'Rejected')) {
            frm.page.remove_inner_button(__('Approve'), 'Actions');
            frm.add_custom_button(__('Approve'), function() {
                let unverified_stages = ['Enquiry', 'Campus Visit', 'Application Form', 'Entrance Test'];
                if (unverified_stages.includes(frm.doc.admission_stage)) {
                    frappe.msgprint({
                        title: __('Incomplete Admission Stages'),
                        indicator: 'red',
                        message: __('Cannot approve Student Applicant while stage is "{0}". Verification of documents must be completed prior to admission approval.', [frm.doc.admission_stage])
                    });
                    return;
                }
                if (!frm.doc.date_of_birth) {
                    frappe.msgprint({
                        title: __('Missing Information'),
                        indicator: 'red',
                        message: __('Date of Birth is mandatory before approving admission.')
                    });
                    return;
                }
                if (!frm.doc.gender) {
                    frappe.msgprint({
                        title: __('Missing Information'),
                        indicator: 'red',
                        message: __('Gender is mandatory before approving admission.')
                    });
                    return;
                }
                frm.set_value('application_status', 'Approved');
                frm.save_or_update();
            }, 'Actions');
        }
    },
    application_status: function(frm) {
        if (frm.doc.application_status === 'Approved') {
            let unverified_stages = ['Enquiry', 'Campus Visit', 'Application Form', 'Entrance Test'];
            if (unverified_stages.includes(frm.doc.admission_stage) || !frm.doc.date_of_birth || !frm.doc.gender) {
                frappe.msgprint({
                    title: __('Incomplete Admission Stages'),
                    indicator: 'red',
                    message: __('Cannot approve Student Applicant while stage is "{0}". Verification of documents must be completed prior to admission approval.', [frm.doc.admission_stage])
                });
                setTimeout(function() {
                    frm.set_value('application_status', frm.doc.__saved_application_status || 'Applied');
                    frm.refresh_field('application_status');
                }, 50);
            }
        }
    },
    before_save: function(frm) {
        if (frm.doc.application_status === 'Approved') {
            let unverified_stages = ['Enquiry', 'Campus Visit', 'Application Form', 'Entrance Test'];
            if (unverified_stages.includes(frm.doc.admission_stage) || !frm.doc.date_of_birth || !frm.doc.gender) {
                frm.set_value('application_status', frm.doc.__saved_application_status || 'Applied');
            }
        }
    }
});
