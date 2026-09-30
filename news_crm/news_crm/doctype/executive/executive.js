// Copyright (c) 2026, shabas and contributors
// For license information, please see license.txt

frappe.ui.form.on('Executive', {
	employee: function(frm) {
		if (frm.doc.employee) {
			frappe.db.get_value('Employee', frm.doc.employee, 'employee_name').then(r => {
				if (r && r.message && r.message.employee_name) {
					frm.set_value('executive_name', r.message.employee_name);
				}
			});
		}
	}
});
