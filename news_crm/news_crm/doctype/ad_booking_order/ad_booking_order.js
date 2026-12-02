// Copyright (c) 2026, Shabas Ahammed (shabaseravannur3@gmail.com) and contributors
// For license information, please see license.txt

frappe.ui.form.on("Ad Booking Order", {
    refresh: function(frm) {
        if (frm.doc.docstatus === 1) {
            frm.set_read_only();
        }

        if (frm.doc.opportunity) {
            frm.add_custom_button(__("<- Back to Opportunity"), function() {
                frappe.set_route("Form", "Opportunity", frm.doc.opportunity);
            }).addClass("btn-primary");
        }
    },
    release_order: function(frm) {
        if (frm.doc.release_order) {
            frappe.db.get_doc("Ad Release Order", frm.doc.release_order).then(ro => {
                if (ro.opportunity) frm.set_value("opportunity", ro.opportunity);
                if (ro.proposal_reference) frm.set_value("proposal_reference", ro.proposal_reference);
                if (ro.party_type) frm.set_value("party_type", ro.party_type);
                if (ro.client) frm.set_value("client", ro.client);
                if (ro.agency) frm.set_value("agency", ro.agency);
                if (ro.customer) frm.set_value("customer", ro.customer);
                if (ro.executive) frm.set_value("executive", ro.executive);
                if (ro.company) frm.set_value("company", ro.company);
                if (ro.total_ro_amount) frm.set_value("total_bo_amount", ro.total_ro_amount);

                if (ro.platform && ro.platform.length) {
                    frm.clear_table("platform");
                    ro.platform.forEach(p => {
                        let row = frm.add_child("platform");
                        row.platform = p.platform;
                    });
                    frm.refresh_field("platform");
                } else {
                    frm.clear_table("platform");
                    frm.refresh_field("platform");
                }
            });
        }
    },
    proposal_reference: function(frm) {
        if (frm.doc.proposal_reference && !frm.doc.release_order) {
            frappe.db.get_doc("Ad Proposal", frm.doc.proposal_reference).then(prop => {
                if (prop.company) frm.set_value("company", prop.company);
                if (prop.opportunity && !frm.doc.opportunity) frm.set_value("opportunity", prop.opportunity);
                if (prop.party_type) frm.set_value("party_type", prop.party_type);
                if (prop.client) frm.set_value("client", prop.client);
                if (prop.agency) frm.set_value("agency", prop.agency);
                if (prop.customer) frm.set_value("customer", prop.customer);
                if (prop.executive) frm.set_value("executive", prop.executive);
                if (prop.final_amount) frm.set_value("total_bo_amount", prop.final_amount);

                if (prop.platform && prop.platform.length) {
                    frm.clear_table("platform");
                    prop.platform.forEach(p => {
                        let row = frm.add_child("platform");
                        row.platform = p.platform;
                    });
                    frm.refresh_field("platform");
                } else {
                    frm.clear_table("platform");
                    frm.refresh_field("platform");
                }
            });
        }
    },
    opportunity: function(frm) {
        if (frm.doc.opportunity && !frm.doc.release_order && !frm.doc.proposal_reference) {
            frappe.db.get_doc("Opportunity", frm.doc.opportunity).then(opp => {
                if (opp.company) frm.set_value("company", opp.company);
                if (opp.party_type) frm.set_value("party_type", opp.party_type);
                if (opp.marketing_client) frm.set_value("client", opp.marketing_client);
                if (opp.marketing_agency) frm.set_value("agency", opp.marketing_agency);
                if (opp.customer) frm.set_value("customer", opp.customer);
                else if (opp.party_name) frm.set_value("customer", opp.party_name);

                if (opp.executive) frm.set_value("executive", opp.executive);

                if (opp.platform && opp.platform.length) {
                    frm.clear_table("platform");
                    opp.platform.forEach(p => {
                        let row = frm.add_child("platform");
                        row.platform = p.platform;
                    });
                    frm.refresh_field("platform");
                } else {
                    frm.clear_table("platform");
                    frm.refresh_field("platform");
                }
            });
        }
    },
    client: function(frm) {
        if (frm.doc.party_type === "Client" && frm.doc.client) {
            frm.set_value("customer", frm.doc.client);
        }
    },
    agency: function(frm) {
        if (frm.doc.party_type === "Agency" && frm.doc.agency) {
            frm.set_value("customer", frm.doc.agency);
        }
    }
});
