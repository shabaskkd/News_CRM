// Copyright (c) 2026, Shabas Ahammed (shabaseravannur3@gmail.com) and contributors
// For license information, please see license.txt

frappe.ui.form.on("Office Unit", {
	branch: function(frm) {
		if (frm.doc.branch) {
			frappe.db.get_value("Branch", frm.doc.branch, "region", (r) => {
				if (r && r.region) {
					frm.set_value("region", r.region);
				}
			});
		}
	}
});
