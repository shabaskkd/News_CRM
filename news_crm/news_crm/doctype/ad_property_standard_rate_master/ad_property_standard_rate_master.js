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
			frappe.db.get_value('Ad Property Master', frm.doc.property, ['media_type', 'calculation_method', 'description', 'reference_image'], (r) => {
				if (r) {
					if (r.media_type) {
						frm.set_value('delivery_media_type', r.media_type);
						frm.set_value('media_type', r.media_type);
					}
					if (r.calculation_method) {
						frm.set_value('calculation_method', r.calculation_method);
					}
					if (r.description && !frm.doc.description) {
						frm.set_value('description', r.description);
					}
					if (r.reference_image && !frm.doc.reference_image) {
						frm.set_value('reference_image', r.reference_image);
					}
					frm.trigger('toggle_fields');
					render_preview(frm);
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

	reference_image: function(frm) {
		render_preview(frm);
	},

	toggle_fields: function(frm) {
		const media = frm.doc.media_type;
		const method = frm.doc.calculation_method;

		const is_tv = (media === 'TV' || media === 'Television');
		const is_tv_seconds = (is_tv && method === 'Seconds');
		const is_tv_other = (is_tv && method !== 'Seconds');
		const is_event = (media === 'Event');
		const is_digital = (media === 'Digital');

		frm.toggle_reqd('standard_rate', !is_tv_seconds && (!frm.doc.program_rates || frm.doc.program_rates.length === 0));
		frm.toggle_reqd('time_slots', is_tv_seconds);
		frm.toggle_reqd('event', is_event);
		frm.toggle_reqd('platform', is_digital);
		frm.toggle_reqd('digital_category', is_digital);

		frm.toggle_display('standard_rate', !is_tv_seconds);
		frm.toggle_display('time_slots', is_tv_seconds);
		frm.toggle_display(['program', 'program_rates'], is_tv_other);
		frm.toggle_display('event', is_event);
		frm.toggle_display('platform', is_digital);
		frm.toggle_display('digital_category', is_digital);
		render_preview(frm);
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

function render_preview(frm) {
	if (!frm.fields_dict.preview_html) return;
	let ref_img = frm.doc.reference_image;
	if (!ref_img && frm.doc.property) {
		frappe.db.get_value('Ad Property Master', frm.doc.property, ['reference_image', 'logo_position'], (p) => {
			if (p && p.reference_image) {
				frm.set_value('reference_image', p.reference_image);
				render_preview_dom(frm, p.reference_image, p.logo_position || 'Top Right');
			}
		});
		return;
	}
	render_preview_dom(frm, ref_img, 'Top Right');
}

function render_preview_dom(frm, ref_img, logo_pos) {
	if (!ref_img) {
		frm.get_field('preview_html').$wrapper.html('');
		return;
	}
	let html = `
		<div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 12px; margin-top: 10px;">
			<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
				<h6 style="margin: 0; color: #1e293b; font-weight: 600;">📺 Broadcast Screen / Property Reference</h6>
				<span class="badge badge-info" style="font-size: 11px;">Property: ${frm.doc.property || ''}</span>
			</div>
			<div style="position: relative; max-width: 600px; margin: 0 auto; border-radius: 6px; overflow: hidden; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); border: 2px solid #0f172a;">
				<img src="${ref_img}" style="width: 100%; height: auto; display: block;" />
			</div>
		</div>
	`;
	frm.get_field('preview_html').$wrapper.html(html);
}
