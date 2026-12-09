// DEF-046: Fix Assessment Plan criteria wiping when Maximum Score is entered after criteria
frappe.ui.form.on('Assessment Plan', {
    maximum_assessment_score: function (frm) {
        // If criteria rows already exist, do NOT wipe them
        if (frm.doc.assessment_criteria && frm.doc.assessment_criteria.length > 0) {
            // Recalculate weights if applicable, but keep existing criteria rows intact
            return;
        }
        // If table is empty, trigger standard course criteria population
        frm.trigger('course');
    }
});
