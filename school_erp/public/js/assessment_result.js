frappe.ui.form.on('Assessment Result', {
    onload: function(frm) {
        if (frm.dashboard && frm.dashboard.chart_area && !frm.dashboard.chart_area.empty) {
            frm.dashboard.chart_area.empty = function() {
                frm.dashboard.chart_area.body && frm.dashboard.chart_area.body.empty();
                return frm.dashboard.chart_area.wrapper || $([]);
            };
        }
        if (frm.is_new()) {
            if (!frm.doc.school) {
                frappe.db.get_value('User Permission', {'user': frappe.session.user, 'allow': 'School'}, 'for_value')
                    .then(r => {
                        if (r && r.message && r.message.for_value) {
                            frm.set_value('school', r.message.for_value);
                        }
                    });
            }
        }
    },
    refresh: function(frm) {
        if (frm.dashboard && frm.dashboard.chart_area && !frm.dashboard.chart_area.empty) {
            frm.dashboard.chart_area.empty = function() {
                frm.dashboard.chart_area.body && frm.dashboard.chart_area.body.empty();
                return frm.dashboard.chart_area.wrapper || $([]);
            };
        }
        if (frm.is_new()) {
            setTimeout(function() {
                // Focus Assessment Plan instead of School dropdown so it doesn't cover Assessment Plan
                var plan_field = frm.get_field('assessment_plan');
                if (plan_field && plan_field.$input) {
                    plan_field.$input.focus();
                }
            }, 300);
        }
    },
    setup_chart: function(frm) {
        let labels = [], maximum_scores = [], scores = [];
        $.each(frm.doc.details || [], function(_i, e) {
            labels.push(e.assessment_criteria);
            maximum_scores.push(e.maximum_score);
            scores.push(e.score);
        });
        if (labels.length && maximum_scores.length && scores.length && frm.dashboard && frm.dashboard.chart_area) {
            frm.dashboard.chart_area.show();
            frm.dashboard.chart_area.body.empty();
            frm.dashboard.show();
            new frappe.Chart('.form-graph', {
                title: 'Assessment Results',
                data: {
                    labels: labels,
                    datasets: [
                        { name: 'Maximum Score', chartType: 'bar', values: maximum_scores },
                        { name: 'Score Obtained', chartType: 'bar', values: scores },
                    ],
                },
                colors: ['#4CA746', '#98D85B'],
                type: 'bar',
            });
        }
    }
});
