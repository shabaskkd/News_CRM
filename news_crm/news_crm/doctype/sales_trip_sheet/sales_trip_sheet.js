// Copyright (c) 2026, Shabas Ahammed (shabaseravannur3@gmail.com) and contributors
// For license information, please see license.txt

frappe.ui.form.on('Sales Trip Sheet', {
	starting_km: function(frm) {
		calculate_distance(frm);
	},
	ending_km: function(frm) {
		calculate_distance(frm);
	},
	km_charge: function(frm) {
		calculate_distance(frm);
	},
	breakfast: function(frm) {
		calculate_food(frm);
	},
	lunch: function(frm) {
		calculate_food(frm);
	},
	dinner: function(frm) {
		calculate_food(frm);
	}
});

function calculate_distance(frm) {
	if (frm.doc.starting_km != null && frm.doc.ending_km != null && frm.doc.ending_km >= frm.doc.starting_km) {
		let dist = frm.doc.ending_km - frm.doc.starting_km;
		frm.set_value('total_distance', dist);
		if (frm.doc.km_charge) {
			frm.set_value('total_km_charge', dist * frm.doc.km_charge);
		}
	}
}

function calculate_food(frm) {
	let total = (frm.doc.breakfast || 0) + (frm.doc.lunch || 0) + (frm.doc.dinner || 0);
	frm.set_value('total_food_allowance', total);
}
