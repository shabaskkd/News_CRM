// Copyright (c) 2026, Shabas Ahammed (shabaseravannur3@gmail.com) and contributors
// For license information, please see license.txt

frappe.ui.form.on("Executive", {
	onload: function(frm) {
		if (frm.is_new() && !frm.doc.party_type) {
			frm.set_value("party_type", "Employee");
		}
	},
	party_type: function(frm) {
		if (frm.doc.party_type === "Employee") {
			frm.set_value("supplier", null);
			if (frm.doc.employee) {
				frm.trigger("employee");
			} else {
				frm.set_value("executive_name", "");
			}
		} else if (frm.doc.party_type === "Supplier") {
			frm.set_value("employee", null);
			if (frm.doc.supplier) {
				frm.trigger("supplier");
			} else {
				frm.set_value("executive_name", "");
			}
		}
	},
	employee: function(frm) {
		if (frm.doc.employee) {
			frappe.db.get_value("Employee", frm.doc.employee, "employee_name").then(r => {
				if (r && r.message && r.message.employee_name) {
					frm.set_value("executive_name", r.message.employee_name);
				}
			});
		}
	},
	supplier: function(frm) {
		if (frm.doc.supplier) {
			frappe.db.get_value("Supplier", frm.doc.supplier, "supplier_name").then(r => {
				if (r && r.message && r.message.supplier_name) {
					frm.set_value("executive_name", r.message.supplier_name);
				}
			});
		}
	}
});
