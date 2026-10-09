frappe.ui.form.on('Ad Property Standard Rate Master', {
	setup: function(frm) {
		frm.set_query('property', function() {
			return {
				filters: {
					'status': 'Active'
				}
			};
		});
		frm.set_query('program', function() {
			return {
				filters: {
					'status': 'Active'
				}
			};
		});
		frm.set_query('event', function() {
			return {
				filters: {
					'status': 'Active'
				}
			};
		});
		frm.set_query('platform', function() {
			return {
				filters: {
					'status': 'Active'
				}
			};
		});
		frm.set_query('digital_category', function() {
			return {
				filters: {
					'status': 'Active'
				}
			};
		});
	},

	refresh: function(frm) {
		frm.trigger('toggle_fields');
	},

	property: function(frm) {
		if (frm.doc.property) {
			frappe.db.get_value('Ad Property Master', frm.doc.property, ['media_type', 'calculation_method'], (r) => {
				if (r) {
					if (r.media_type) {
						frm.set_value('delivery_media_type', r.media_type);
						frm.set_value('media_type', r.media_type);
					}
					if (r.calculation_method) {
						frm.set_value('calculation_method', r.calculation_method);
					}
					frm.trigger('toggle_fields');
				}
			});
		}
	},

	media_type: function(frm) {
		frm.trigger('toggle_fields');
	},

	calculation_method: function(frm) {
		frm.trigger('toggle_fields');
	},

	toggle_fields: function(frm) {
		const media = frm.doc.media_type;
		const method = frm.doc.calculation_method;

		const is_tv = (media === 'TV' || media === 'Television');
		const is_tv_seconds = (is_tv && method === 'Seconds');
		const is_tv_other = (is_tv && method !== 'Seconds');
		const is_event = (media === 'Event');
		const is_digital = (media === 'Digital');

		frm.toggle_reqd('standard_rate', !is_tv_seconds);
		frm.toggle_reqd('time_slots', is_tv_seconds);
		frm.toggle_reqd('program', is_tv_other);
		frm.toggle_reqd('event', is_event);
		frm.toggle_reqd('platform', is_digital);
		frm.toggle_reqd('digital_category', is_digital);

		frm.toggle_display('standard_rate', !is_tv_seconds);
		frm.toggle_display('time_slots', is_tv_seconds);
		frm.toggle_display('program', is_tv_other);
		frm.toggle_display('event', is_event);
		frm.toggle_display('platform', is_digital);
		frm.toggle_display('digital_category', is_digital);
	},

	validate: function(frm) {
		const media = frm.doc.media_type;
		const method = frm.doc.calculation_method;
		const is_tv = (media === 'TV' || media === 'Television');

		if (is_tv) {
			if (method === 'Seconds') {
				const has_slots = frm.doc.time_slots && frm.doc.time_slots.length > 0;
				if (!has_slots && (!frm.doc.start_time || !frm.doc.end_time)) {
					frappe.msgprint(__('For TV with Seconds calculation, please add Time Slot rows with Start Time, End Time, and Rate.'));
					frappe.validated = false;
				}
				if (has_slots) {
					for (let i = 0; i < frm.doc.time_slots.length; i++) {
						let row = frm.doc.time_slots[i];
						if (!row.start_time || !row.end_time) {
							frappe.msgprint(__('Row #{0}: Start Time and End Time are required.', [i + 1]));
							frappe.validated = false;
							break;
						}
						if (!row.standard_rate || flt(row.standard_rate) <= 0) {
							frappe.msgprint(__('Row #{0}: Standard Rate must be greater than 0.', [i + 1]));
							frappe.validated = false;
							break;
						}
					}
					// Auto set parent standard_rate from first slot if not filled
					if (!flt(frm.doc.standard_rate) && frm.doc.time_slots[0]) {
						frm.set_value('standard_rate', frm.doc.time_slots[0].standard_rate);
					}
				}
			} else {
				if (!frm.doc.program) {
					frappe.msgprint(__('For TV with {0} calculation, a Program must be specified.', [method]));
					frappe.validated = false;
				}
				if (!flt(frm.doc.standard_rate) || flt(frm.doc.standard_rate) <= 0) {
					frappe.msgprint(__('Standard Rate is required.'));
					frappe.validated = false;
				}
			}
		} else if (media === 'Event') {
			if (!frm.doc.event) {
				frappe.msgprint(__('For Event media type, an Event must be selected.'));
				frappe.validated = false;
			}
			if (!flt(frm.doc.standard_rate) || flt(frm.doc.standard_rate) <= 0) {
				frappe.msgprint(__('Standard Rate is required.'));
				frappe.validated = false;
			}
		} else if (media === 'Digital') {
			if (!frm.doc.platform) {
				frappe.msgprint(__('For Digital media type, a Digital Platform must be selected.'));
				frappe.validated = false;
			}
			if (!frm.doc.digital_category) {
				frappe.msgprint(__('For Digital media type, a Digital Category must be selected.'));
				frappe.validated = false;
			}
			if (!flt(frm.doc.standard_rate) || flt(frm.doc.standard_rate) <= 0) {
				frappe.msgprint(__('Standard Rate is required.'));
				frappe.validated = false;
			}
		}
	}
});

frappe.ui.form.on('Ad Property Time Slot Rate', {
	time_slots_add: function(frm) {
		// Default to subsequent slot if previous slot exists
		let slots = frm.doc.time_slots || [];
		if (slots.length > 1) {
			let prev = slots[slots.length - 2];
			let curr = slots[slots.length - 1];
			if (prev.end_time && !curr.start_time) {
				curr.start_time = prev.end_time;
				frm.refresh_field('time_slots');
			}
		}
	}
});
