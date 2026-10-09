// Copyright (c) 2026, shabas and contributors
// For license information, please see license.txt

frappe.ui.form.on('Ad Booking Order', {
    refresh: function(frm) {
        if (frm.doc.docstatus === 1) {
            frm.set_read_only();
        }

        if (frm.doc.opportunity) {
            frm.add_custom_button(__('<- Back to Opportunity'), function() {
                frappe.set_route('Form', 'Opportunity', frm.doc.opportunity);
            }).addClass('btn-primary');
        }
    },
    release_order: function(frm) {
        if (frm.doc.release_order) {
            frappe.db.get_doc('Ad Release Order', frm.doc.release_order).then(ro => {
                if (ro.opportunity) frm.set_value('opportunity', ro.opportunity);
                if (ro.proposal_reference) frm.set_value('proposal_reference', ro.proposal_reference);
                if (ro.party_type) frm.set_value('party_type', ro.party_type);
                if (ro.client) frm.set_value('client', ro.client);
                if (ro.agency) frm.set_value('agency', ro.agency);
                if (ro.customer) frm.set_value('customer', ro.customer);
                if (ro.executive) frm.set_value('executive', ro.executive);
                if (ro.company) frm.set_value('company', ro.company);
                if (ro.total_ro_amount) frm.set_value('total_bo_amount', ro.total_ro_amount);

                if (ro.media_types && ro.media_types.length) {
                    frm.clear_table('media_types');
                    ro.media_types.forEach(m => {
                        let row = frm.add_child('media_types');
                        row.media_type = m.media_type;
                    });
                    frm.refresh_field('media_types');
                }
            });
        }
    },
    client: function(frm) {
        if (frm.doc.party_type === 'Client' && frm.doc.client) {
            frm.set_value('customer', frm.doc.client);
        }
    },
    agency: function(frm) {
        if (frm.doc.party_type === 'Agency' && frm.doc.agency) {
            frm.set_value('customer', frm.doc.agency);
        }
    }
});
