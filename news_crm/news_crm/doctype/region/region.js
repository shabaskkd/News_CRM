// Copyright (c) 2026, shabas and contributors
// For license information, please see license.txt

frappe.ui.form.on("Region", {
	setup(frm) {
		frm.set_query("company", "companies", function(doc, cdt, cdn) {
			const selected = (doc.companies || [])
				.map(r => r.company)
				.filter(c => Boolean(c));
			return {
				filters: selected.length > 0 ? [["Company", "name", "not in", selected]] : []
			};
		});
	}
});
