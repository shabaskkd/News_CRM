// Copyright (c) 2026, Shabas Ahammed (shabaseravannur3@gmail.com) and contributors
// For license information, please see license.txt

frappe.ui.form.on('Ad Opportunity Activity', {
    onload: function(frm) {
        frappe.set_route('List', 'Sales Meeting Register');
    },
    refresh: function(frm) {
        frappe.set_route('List', 'Sales Meeting Register');
    }
});

frappe.listview_settings['Ad Opportunity Activity'] = {
    onload: function(listview) {
        frappe.set_route('List', 'Sales Meeting Register');
    }
};
