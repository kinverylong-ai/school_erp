frappe.ui.form.on('Fees', {
    refresh: function(frm) {
        if (frm.doc.docstatus === 1) {
            if (flt(frm.doc.outstanding_amount) === 0) {
                frm.page.set_indicator(__('Paid'), 'green');
            } else if (flt(frm.doc.outstanding_amount) > 0 && flt(frm.doc.outstanding_amount) < flt(frm.doc.grand_total)) {
                frm.page.set_indicator(__('Partly Paid'), 'orange');
            } else if (frm.doc.due_date && frm.doc.due_date < frappe.datetime.get_today()) {
                frm.page.set_indicator(__('Overdue'), 'red');
            } else {
                frm.page.set_indicator(__('Unpaid'), 'orange');
            }
        }
    },

    concession_category: function(frm) {
        let cat = frm.doc.concession_category || 'None';
        let discount_pct = 0.0;
        if (cat.indexOf('25%') !== -1 || cat.indexOf('Sibling') !== -1) {
            discount_pct = 0.25;
        } else if (cat.indexOf('50%') !== -1 || cat.indexOf('Staff') !== -1) {
            discount_pct = 0.50;
        } else if (cat.indexOf('100%') !== -1 || cat.indexOf('EWS') !== -1 || cat.indexOf('Merit') !== -1) {
            discount_pct = 1.00;
        } else if (cat.indexOf('Sports') !== -1) {
            discount_pct = 0.30;
        }

        let components = frm.doc.components || [];
        let concession_row = null;
        let tuition = 0.0;
        let non_concession_total = 0.0;

        components.forEach(function(c) {
            let cat_name = c.fees_category || c.fee_category || '';
            if (cat_name === 'Fee Concession / Discount') {
                concession_row = c;
            } else {
                non_concession_total += flt(c.amount);
                if (cat_name.indexOf('Tuition') !== -1) {
                    tuition += flt(c.amount);
                }
            }
        });

        if (tuition === 0.0) {
            tuition = non_concession_total;
        }

        let concession_amount = 0.0;
        if (discount_pct > 0) {
            if (discount_pct === 1.0) {
                concession_amount = Math.round(non_concession_total * 100) / 100;
            } else {
                concession_amount = Math.round(tuition * discount_pct * 100) / 100;
            }
        }

        if (concession_amount > 0) {
            if (concession_row) {
                concession_row.amount = -concession_amount;
            } else {
                let row = frm.add_child('components');
                row.fees_category = 'Fee Concession / Discount';
                row.amount = -concession_amount;
            }
        } else if (concession_row) {
            frm.doc.components = components.filter(function(c) {
                return (c.fees_category || c.fee_category) !== 'Fee Concession / Discount';
            });
        }

        let total = 0.0;
        (frm.doc.components || []).forEach(function(c) {
            total += flt(c.amount);
        });
        frm.set_value('grand_total', Math.max(0, total));
        frm.refresh_field('components');
        frm.refresh_field('grand_total');
    }
});
