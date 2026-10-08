// Copyright (c) 2026, shabas and contributors
// For license information, please see license.txt

frappe.ui.form.on('Sales Meeting Register', {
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
    opportunity: function(frm) {
        if (frm.doc.opportunity) {
            frappe.db.get_doc('Opportunity', frm.doc.opportunity).then(opp => {
                if (opp.party_type) frm.set_value('party_type', opp.party_type);
                if (opp.marketing_client) frm.set_value('client', opp.marketing_client);
                if (opp.marketing_agency) frm.set_value('agency', opp.marketing_agency);
                if (opp.customer) frm.set_value('customer', opp.customer);
                else if (opp.party_name) frm.set_value('customer', opp.party_name);

                if (opp.executive) frm.set_value('executive', opp.executive);
                if (opp.company) frm.set_value('company', opp.company);

                // Copy media_types from opportunity if any
                if (opp.media_types && opp.media_types.length) {
                    frm.clear_table('media_types');
                    opp.media_types.forEach(m => {
                        let row = frm.add_child('media_types');
                        row.media_type = m.media_type;
                    });
                    frm.refresh_field('media_types');
                }
            });
        }
    },
    company: function(frm) {
        if (frm.doc.travel_type) {
            frm.trigger('travel_type');
        }
        calculate_meeting_bata(frm);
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
    },
    activity_type: function(frm) {
        if (frm.doc.activity_type === 'Offline Meeting') {
            calculate_meeting_bata(frm);
        }
    },
    executive: function(frm) {
        if (frm.doc.executive) {
            frappe.db.get_value('Executive', frm.doc.executive, 'employee').then(r => {
                if (r && r.message && r.message.employee) {
                    frm.set_value('employee', r.message.employee);
                    if (frm.doc.travel_type) {
                        frm.trigger('travel_type');
                    }
                    calculate_meeting_bata(frm);
                }
            });
        }
    },
    starting_km: function(frm) {
        calculate_distance(frm);
        calculate_meeting_bata(frm);
    },
    ending_km: function(frm) {
        calculate_distance(frm);
        calculate_meeting_bata(frm);
    },
    travel_type: function(frm) {
        if (!frm.doc.travel_type) return;
        check_travel_claim_eligibility(frm, (is_eligible, settings) => {
            if (!is_eligible) {
                frm.set_value('km_charge', 0);
                frm.set_value('bata', 0);
                return;
            }
            let matched_rate = null;
            if (settings && settings.travel_type_rates && settings.travel_type_rates.length) {
                let r = settings.travel_type_rates.find(row => row.travel_type === frm.doc.travel_type);
                if (r && flt(r.amount) > 0) {
                    matched_rate = flt(r.amount);
                }
            }
            if (matched_rate == null && settings && settings.travel_type === frm.doc.travel_type && flt(settings.amount) > 0) {
                matched_rate = flt(settings.amount);
            }
            if (matched_rate == null) {
                matched_rate = (frm.doc.travel_type === 'BIKE') ? 5.0 : 10.0;
            }
            frm.set_value('km_charge', matched_rate);
        });
    },
    starting_date_and_time: function(frm) {
        calculate_hours(frm);
        calculate_meeting_bata(frm);
    },
    ending_date_and_time: function(frm) {
        calculate_hours(frm);
        calculate_meeting_bata(frm);
    }
});

function check_travel_claim_eligibility(frm, callback) {
    let company = frm.doc.company;
    if (frm.doc.employee) {
        frappe.db.get_value('Employee', frm.doc.employee, 'company').then(r => {
            let emp_company = (r && r.message && r.message.company) || company;
            _verify_company_in_settings(emp_company, callback);
        });
    } else {
        _verify_company_in_settings(company, callback);
    }
}

function _verify_company_in_settings(company, callback) {
    if (!company) {
        callback(false, null);
        return;
    }
    frappe.db.get_doc('CRM Account Setting').then(settings => {
        let ledgers = (settings && settings.employee_expense_ledgers) || [];
        let eligible = ledgers.some(r => r.company === company && (r.enable_travel_claim == null || r.enable_travel_claim === 1));
        callback(eligible, settings);
    }).catch(() => {
        callback(false, null);
    });
}

function calculate_distance(frm) {
    if (frm.doc.starting_km != null && frm.doc.ending_km != null) {
        let start = flt(frm.doc.starting_km);
        let end = flt(frm.doc.ending_km);
        if (end >= start) {
            frm.set_value('total_distance', end - start);
        }
    }
}

function calculate_hours(frm) {
    if (frm.doc.starting_date_and_time && frm.doc.ending_date_and_time) {
        let start = new Date(frm.doc.starting_date_and_time);
        let end = new Date(frm.doc.ending_date_and_time);
        if (end >= start) {
            let diff_ms = end - start;
            let hours = (diff_ms / (1000 * 60 * 60)).toFixed(2);
            frm.set_value('total_hours', flt(hours));
        }
    }
}

function calculate_meeting_bata(frm) {
    if (frm.doc.activity_type !== 'Offline Meeting') {
        return;
    }
    // Only calculate if we have executive or dates or distance
    if (!frm.doc.executive && !frm.doc.starting_date_and_time) {
        return;
    }
    check_travel_claim_eligibility(frm, (is_eligible) => {
        if (!is_eligible) {
            frm.set_value('bata', 0);
            frm.set_value('km_charge', 0);
            return;
        }
        frappe.call({
            method: 'news_crm.news_crm.doctype.sales_meeting_register.sales_meeting_register.calculate_sales_meeting_batta',
            args: {
                executive: frm.doc.executive,
                starting_date_and_time: frm.doc.starting_date_and_time,
                ending_date_and_time: frm.doc.ending_date_and_time,
                total_distance: frm.doc.total_distance || 0,
                total_hours: frm.doc.total_hours || 0
            },
            callback: function(r) {
                if (r.message && r.message.bata !== undefined) {
                    frm.set_value('bata', r.message.bata);
                }
            }
        });
    });
}
