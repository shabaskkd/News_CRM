// Copyright (c) 2026, Shabas Ahammed (shabaseravannur3@gmail.com) and contributors
// For license information, please see license.txt

frappe.ui.form.on('CRM Account Setting', {
	setup: function(frm) {
		frm.set_query('payable_account', 'employee_expense_ledgers', function(doc, cdt, cdn) {
			let row = locals[cdt][cdn];
			let filters = { is_group: 0 };
			if (row && row.company) {
				filters.company = row.company;
			}
			return { filters: filters };
		});
	}
});
