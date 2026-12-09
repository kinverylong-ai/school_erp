// DEF-028: Auto-allocate amount when paid_amount is edited for student fee collections
frappe.ui.form.on('Payment Entry', {
    paid_amount: function (frm) {
        if (frm.doc.party_type === 'Student' && frm.doc.references && frm.doc.references.length > 0) {
            let remaining = flt(frm.doc.paid_amount);
            frm.doc.references.forEach(function (row) {
                let outstanding = flt(row.outstanding_amount);
                let alloc = Math.min(outstanding, remaining);
                frappe.model.set_value(row.doctype, row.name, 'allocated_amount', alloc);
                remaining -= alloc;
            });
            frm.refresh_field('references');
        }
    }
});
