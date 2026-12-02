// Copyright (c) 2026, Shabas Ahammed (shabaseravannur3@gmail.com) and contributors
// For license information, please see license.txt

frappe.ui.form.on('Ad Activity Outcome Master', {
    refresh: function(frm) {
        frappe.db.get_value('Property Setter', {doc_type: 'Opportunity', property: 'options', field_name: 'status'}, 'value').then(r => {
            let options = [];
            if (r && r.message && r.message.value) {
                options = r.message.value.split('\n').filter(Boolean);
            } else {
                options = ['Cold', 'Warm', 'Hot', 'Proposal Sent', 'RO Received', 'Closed Won', 'Closed Lost'];
            }
            frm.set_df_property('default_stage', 'options', options);
        });
    },
    outcome_name: function(frm) {
        if (frm.doc.outcome_name && !frm.doc.default_stage) {
            frm.set_value('default_stage', frm.doc.outcome_name.trim());
        }
    }
});
