frappe.ui.form.on('Ad Proposal', {
	setup: function(frm) {
		setup_property_filters(frm);
	},
	refresh: function(frm) {
		setup_property_filters(frm);
		toggle_media_sections(frm);

		if (frm.doc.is_finalized || frm.doc.docstatus === 1) {
			frm.set_read_only();
		}

		if (frm.is_new() && frm.doc.company) {
			frappe.db.get_value('Company', frm.doc.company, 'default_currency').then(r => {
				if (r && r.message && r.message.default_currency) {
					let comp_curr = r.message.default_currency;
					if (!frm.doc.currency || (frm.doc.currency === 'INR' && comp_curr !== 'INR')) {
						frm.set_value('currency', comp_curr);
					}
				}
			});
		}

		if (!frm.is_new() && (frm.doc.is_finalized || frm.doc.docstatus === 1 || frm.doc.proposal_status === 'Finalized' || frm.doc.proposal_status === 'Accepted')) {
			frm.add_custom_button(__('Create Release Order (RO)'), function() {
				frappe.model.with_doctype('Ad Release Order', function() {
					let ro = frappe.model.get_new_doc('Ad Release Order');
					ro.opportunity = frm.doc.opportunity;
					ro.proposal_reference = frm.doc.name;
					ro.party_type = frm.doc.party_type;
					ro.client = frm.doc.client;
					ro.agency = frm.doc.agency;
					ro.customer = frm.doc.customer;
					ro.executive = frm.doc.executive;
					ro.total_ro_amount = frm.doc.final_amount;
					if (frm.doc.media_types && frm.doc.media_types.length) {
						frm.doc.media_types.forEach(m => {
							let row = frappe.model.add_child(ro, 'media_types');
							row.media_type = m.media_type;
						});
					}
					frappe.set_route('Form', 'Ad Release Order', ro.name);
				});
			}, __('Create'));
		}

		if (!frm.is_new() && !frm.doc.is_finalized && frm.doc.docstatus !== 1) {
			frm.add_custom_button(__('Create Revision'), function() {
				frappe.model.with_doctype('Ad Proposal', function() {
					let new_doc = frappe.model.copy_doc(frm.doc);
					let ver_num = parseInt((frm.doc.proposal_version || 'V1').replace('V', '')) + 1;
					new_doc.proposal_version = 'V' + (isNaN(ver_num) ? 2 : ver_num);
					new_doc.proposal_status = 'Draft';
					new_doc.is_finalized = 0;
					frappe.set_route('Form', 'Ad Proposal', new_doc.name);
				});
			}, __('Actions'));

			frm.add_custom_button(__('Log Negotiation'), function() {
				frappe.new_doc('Ad Proposal Negotiation', {
					opportunity: frm.doc.opportunity,
					proposal_version: frm.doc.name,
					previous_amount: frm.doc.final_amount
				});
			}, __('Actions'));

			if (frm.doc.proposal_status === 'Approved' || frm.doc.proposal_status === 'Draft') {
				frm.add_custom_button(__('Mark as Sent'), function() {
					frm.set_value('proposal_status', 'Sent');
					frm.save();
				}, __('Actions'));
			}

			if (frm.doc.proposal_status === 'Sent' || frm.doc.proposal_status === 'Under Negotiation') {
				frm.add_custom_button(__('Finalize / Accept'), function() {
					frm.set_value('proposal_status', 'Finalized');
					frm.set_value('is_finalized', 1);
					frm.save();
				}, __('Actions'));
			}
		}
	},
	opportunity: function(frm) {
		if (frm.doc.opportunity) {
			if (frm.is_new()) {
				frappe.call({
					method: 'news_crm.news_crm.doctype.ad_proposal.ad_proposal.get_next_proposal_version',
					args: { opportunity: frm.doc.opportunity },
					callback: function(r) {
						if (r && r.message) {
							frm.set_value('proposal_version', r.message);
						}
					}
				});
			}
			frappe.db.get_doc('Opportunity', frm.doc.opportunity).then(opp => {
				if (opp.company) {
					frm.set_value('company', opp.company);
					frappe.db.get_value('Company', opp.company, 'default_currency').then(r => {
						if (r && r.message && r.message.default_currency) {
							frm.set_value('currency', r.message.default_currency);
						}
					});
				}
				if (opp.party_type) frm.set_value('party_type', opp.party_type);
				if (opp.marketing_client) frm.set_value('client', opp.marketing_client);
				if (opp.marketing_agency) frm.set_value('agency', opp.marketing_agency);
				if (opp.customer) frm.set_value('customer', opp.customer);
				else if (opp.party_name) frm.set_value('customer', opp.party_name);

				if (opp.executive) frm.set_value('executive', opp.executive);

				if (opp.media_types && opp.media_types.length) {
					frm.clear_table('media_types');
					let mt_names = [];
					opp.media_types.forEach(m => {
						let row = frm.add_child('media_types');
						row.media_type = m.media_type;
						mt_names.push(m.media_type);
					});
					let combined_mt = mt_names.join(', ');
					frm.set_value('media_type', combined_mt);
					frm.refresh_field('media_types');

					frm.set_value('tv_required', (combined_mt.includes('Television') || combined_mt.includes('TV')) ? 1 : 0);
					frm.set_value('digital_required', combined_mt.includes('Digital') ? 1 : 0);
					frm.set_value('event_required', combined_mt.includes('Event') ? 1 : 0);
				} else if (opp.media_type) {
					frm.set_value('media_type', opp.media_type);
					frm.set_value('tv_required', (opp.media_type.includes('Television') || opp.media_type.includes('TV')) ? 1 : 0);
					frm.set_value('digital_required', opp.media_type.includes('Digital') ? 1 : 0);
					frm.set_value('event_required', opp.media_type.includes('Event') ? 1 : 0);
				}
				toggle_media_sections(frm);
			});
		}
	},
	tv_required: function(frm) {
		toggle_media_sections(frm);
	},
	digital_required: function(frm) {
		toggle_media_sections(frm);
	},
	event_required: function(frm) {
		toggle_media_sections(frm);
	},
	company: function(frm) {
		if (frm.doc.company) {
			frappe.db.get_value('Company', frm.doc.company, 'default_currency').then(r => {
				if (r && r.message && r.message.default_currency) {
					frm.set_value('currency', r.message.default_currency);
				}
			});
		}
	},
	tax_amount: function(frm) {
		calculate_totals(frm);
	},
	client: function(frm) {
		if (frm.doc.party_type === 'Client' && frm.doc.client) {
			frm.set_value('customer', frm.doc.client);
		}
		if (frm.doc.client && !frm.doc.client_logo) {
			frappe.db.get_value('Marketing Client', frm.doc.client, 'logo', (r) => {
				if (r && r.logo) {
					frm.set_value('client_logo', r.logo);
				} else {
					frappe.db.get_value('Client', frm.doc.client, 'logo', (r2) => {
						if (r2 && r2.logo) frm.set_value('client_logo', r2.logo);
					});
				}
			});
		}
	},
	agency: function(frm) {
		if (frm.doc.party_type === 'Agency' && frm.doc.agency) {
			frm.set_value('customer', frm.doc.agency);
		}
		if (frm.doc.agency && !frm.doc.client_logo) {
			frappe.db.get_value('Marketing Agency', frm.doc.agency, 'logo', (r) => {
				if (r && r.logo) {
					frm.set_value('client_logo', r.logo);
				} else {
					frappe.db.get_value('Agency', frm.doc.agency, 'logo', (r2) => {
						if (r2 && r2.logo) frm.set_value('client_logo', r2.logo);
					});
				}
			});
		}
	},
	executive: function(frm) {
		if (frm.doc.executive && !frm.doc.client_logo) {
			frappe.db.get_value('Executive', frm.doc.executive, 'logo', (r) => {
				if (r && r.logo) {
					frm.set_value('client_logo', r.logo);
				}
			});
		}
	}
});

function setup_property_filters(frm) {
	let filter = { status: 'Active' };
	frm.set_query('property', 'tv_items', () => ({ filters: filter }));
	frm.set_query('property', 'digital_items', () => ({ filters: filter }));
	frm.set_query('property', 'event_items', () => ({ filters: filter }));

	frm.set_query('program', 'tv_items', () => ({ filters: filter }));
	frm.set_query('platform', 'digital_items', () => ({ filters: filter }));
	frm.set_query('digital_category', 'digital_items', () => ({ filters: filter }));
	frm.set_query('event', 'event_items', () => ({ filters: filter }));
}

function toggle_media_sections(frm) {
	let is_tv = !!cint(frm.doc.tv_required);
	let is_digital = !!cint(frm.doc.digital_required);
	let is_event = !!cint(frm.doc.event_required);

	frm.toggle_display(['sb_tv', 'tv_items'], is_tv);
	frm.toggle_display(['sb_digital', 'digital_items'], is_digital);
	frm.toggle_display(['sb_event', 'event_items'], is_event);
}

function calc_row_amount(frm, cdt, cdn) {
	let row = locals[cdt][cdn];
	let method = row.calculation_method || 'Quantity';
	let qty = flt(row.quantity) || 1;
	let days = cint(row.number_of_days) || 1;
	let months = cint(row.number_of_months) || 1;
	let spots = cint(row.number_of_spots) || 1;
	let seconds = cint(row.duration_seconds) || 1;
	let rate = flt(row.standard_rate) || 0;
	let disc = flt(row.discount_percentage) || 0;

	let gross = 0.0;
	if (method === 'Seconds') {
		gross = qty * days * spots * seconds * rate;
	} else if (method === 'Days') {
		gross = qty * days * rate;
	} else if (method === 'Month') {
		gross = qty * months * rate;
	} else if (method === 'Quantity') {
		gross = qty * rate;
	} else {
		gross = qty * days * spots * rate;
	}

	let disc_amount = (gross * disc) / 100.0;
	let net_rate = rate - (rate * disc / 100.0);
	let amount = gross - disc_amount;

	frappe.model.set_value(cdt, cdn, 'discount_amount', disc_amount);
	frappe.model.set_value(cdt, cdn, 'net_rate', net_rate);
	frappe.model.set_value(cdt, cdn, 'amount', amount);
	calculate_totals(frm);
}

function calculate_totals(frm) {
	let total_rate = 0.0;
	let total_discount = 0.0;

	function sum_table(items) {
		(items || []).forEach(row => {
			let method = row.calculation_method || 'Quantity';
			let qty = flt(row.quantity) || 1;
			let days = cint(row.number_of_days) || 1;
			let months = cint(row.number_of_months) || 1;
			let spots = cint(row.number_of_spots) || 1;
			let seconds = cint(row.duration_seconds) || 1;
			let rate = flt(row.standard_rate) || 0;
			let disc = flt(row.discount_percentage) || 0;

			let gross = 0.0;
			if (method === 'Seconds') {
				gross = qty * days * spots * seconds * rate;
			} else if (method === 'Days') {
				gross = qty * days * rate;
			} else if (method === 'Month') {
				gross = qty * months * rate;
			} else if (method === 'Quantity') {
				gross = qty * rate;
			} else {
				gross = qty * days * spots * rate;
			}

			let disc_amt = (gross * disc) / 100.0;
			total_rate += gross;
			total_discount += disc_amt;
		});
	}

	if (cint(frm.doc.tv_required)) {
		sum_table(frm.doc.tv_items);
	}
	if (cint(frm.doc.digital_required)) {
		sum_table(frm.doc.digital_items);
	}
	if (cint(frm.doc.event_required)) {
		sum_table(frm.doc.event_items);
	}

	let overall_disc_pct = total_rate > 0 ? (total_discount / total_rate) * 100.0 : 0.0;
	let tax = flt(frm.doc.tax_amount) || 0.0;
	let final_amt = (total_rate - total_discount) + tax;

	frm.set_value('total_rate_amount', total_rate);
	frm.set_value('total_discount_amount', total_discount);
	frm.set_value('overall_discount_percentage', overall_disc_pct);
	frm.set_value('final_amount', final_amt);
}

function fetch_tv_rate(frm, cdt, cdn) {
	let row = locals[cdt][cdn];
	if (row.property) {
		frappe.call({
			method: 'news_crm.news_crm.doctype.ad_property_standard_rate_master.ad_property_standard_rate_master.get_property_rate_details',
			args: {
				property_name: row.property,
				media_type: 'Television',
				start_time: row.start_time,
				end_time: row.end_time,
				program: row.program
			},
			callback: function(r) {
				if (r && r.message) {
					frappe.model.set_value(cdt, cdn, 'standard_rate', flt(r.message.standard_rate));
					frappe.model.set_value(cdt, cdn, 'calculation_method', r.message.calculation_method || 'Seconds');
					if (r.message.matched_slot_name) {
						frappe.model.set_value(cdt, cdn, 'time_slot', r.message.matched_slot_name);
					}
					if (!row.start_time && r.message.time_slots && r.message.time_slots.length > 0) {
						let first = r.message.time_slots[0];
						frappe.model.set_value(cdt, cdn, 'start_time', first.start_time);
						frappe.model.set_value(cdt, cdn, 'end_time', first.end_time);
						frappe.model.set_value(cdt, cdn, 'time_slot', first.slot_name || `${first.start_time} - ${first.end_time}`);
					}
				}
				calc_row_amount(frm, cdt, cdn);
			}
		});
	}
}

function fetch_digital_rate(frm, cdt, cdn) {
	let row = locals[cdt][cdn];
	if (row.property) {
		frappe.call({
			method: 'news_crm.news_crm.doctype.ad_property_standard_rate_master.ad_property_standard_rate_master.get_property_rate_details',
			args: {
				property_name: row.property,
				media_type: 'Digital',
				platform: row.platform,
				digital_category: row.digital_category
			},
			callback: function(r) {
				if (r && r.message) {
					frappe.model.set_value(cdt, cdn, 'standard_rate', flt(r.message.standard_rate));
					frappe.model.set_value(cdt, cdn, 'calculation_method', r.message.calculation_method || 'Days');
				}
				calc_row_amount(frm, cdt, cdn);
			}
		});
	}
}

function fetch_event_rate(frm, cdt, cdn) {
	let row = locals[cdt][cdn];
	if (row.property) {
		frappe.call({
			method: 'news_crm.news_crm.doctype.ad_property_standard_rate_master.ad_property_standard_rate_master.get_property_rate_details',
			args: {
				property_name: row.property,
				media_type: 'Event',
				event: row.event
			},
			callback: function(r) {
				if (r && r.message) {
					frappe.model.set_value(cdt, cdn, 'standard_rate', flt(r.message.standard_rate));
					frappe.model.set_value(cdt, cdn, 'calculation_method', r.message.calculation_method || 'Quantity');
				}
				calc_row_amount(frm, cdt, cdn);
			}
		});
	}
}

// 1. TV Line Item Handlers
frappe.ui.form.on('Ad Proposal TV Item', {
	property: function(frm, cdt, cdn) {
		let row = locals[cdt][cdn];
		frappe.db.get_value('Ad Property Master', row.property, 'description', (d) => {
			if (d && d.description && !row.description) {
				frappe.model.set_value(cdt, cdn, 'description', d.description);
			}
			fetch_tv_rate(frm, cdt, cdn);
		});
	},
	start_time: function(frm, cdt, cdn) { fetch_tv_rate(frm, cdt, cdn); },
	end_time: function(frm, cdt, cdn) { fetch_tv_rate(frm, cdt, cdn); },
	program: function(frm, cdt, cdn) { fetch_tv_rate(frm, cdt, cdn); },
	quantity: function(frm, cdt, cdn) { calc_row_amount(frm, cdt, cdn); },
	number_of_days: function(frm, cdt, cdn) { calc_row_amount(frm, cdt, cdn); },
	number_of_months: function(frm, cdt, cdn) { calc_row_amount(frm, cdt, cdn); },
	number_of_spots: function(frm, cdt, cdn) { calc_row_amount(frm, cdt, cdn); },
	duration_seconds: function(frm, cdt, cdn) { calc_row_amount(frm, cdt, cdn); },
	standard_rate: function(frm, cdt, cdn) { calc_row_amount(frm, cdt, cdn); },
	discount_percentage: function(frm, cdt, cdn) { calc_row_amount(frm, cdt, cdn); },
	tv_items_remove: function(frm) { calculate_totals(frm); }
});

// 2. Digital Line Item Handlers
frappe.ui.form.on('Ad Proposal Digital Item', {
	property: function(frm, cdt, cdn) {
		let row = locals[cdt][cdn];
		frappe.db.get_value('Ad Property Master', row.property, 'description', (d) => {
			if (d && d.description && !row.description) {
				frappe.model.set_value(cdt, cdn, 'description', d.description);
			}
			fetch_digital_rate(frm, cdt, cdn);
		});
	},
	platform: function(frm, cdt, cdn) { fetch_digital_rate(frm, cdt, cdn); },
	digital_category: function(frm, cdt, cdn) { fetch_digital_rate(frm, cdt, cdn); },
	quantity: function(frm, cdt, cdn) { calc_row_amount(frm, cdt, cdn); },
	number_of_days: function(frm, cdt, cdn) { calc_row_amount(frm, cdt, cdn); },
	number_of_months: function(frm, cdt, cdn) { calc_row_amount(frm, cdt, cdn); },
	number_of_spots: function(frm, cdt, cdn) { calc_row_amount(frm, cdt, cdn); },
	duration_seconds: function(frm, cdt, cdn) { calc_row_amount(frm, cdt, cdn); },
	standard_rate: function(frm, cdt, cdn) { calc_row_amount(frm, cdt, cdn); },
	discount_percentage: function(frm, cdt, cdn) { calc_row_amount(frm, cdt, cdn); },
	digital_items_remove: function(frm) { calculate_totals(frm); }
});

// 3. Event Line Item Handlers
frappe.ui.form.on('Ad Proposal Event Item', {
	property: function(frm, cdt, cdn) {
		let row = locals[cdt][cdn];
		frappe.db.get_value('Ad Property Master', row.property, 'description', (d) => {
			if (d && d.description && !row.description) {
				frappe.model.set_value(cdt, cdn, 'description', d.description);
			}
			fetch_event_rate(frm, cdt, cdn);
		});
	},
	event: function(frm, cdt, cdn) { fetch_event_rate(frm, cdt, cdn); },
	quantity: function(frm, cdt, cdn) { calc_row_amount(frm, cdt, cdn); },
	number_of_days: function(frm, cdt, cdn) { calc_row_amount(frm, cdt, cdn); },
	number_of_months: function(frm, cdt, cdn) { calc_row_amount(frm, cdt, cdn); },
	number_of_spots: function(frm, cdt, cdn) { calc_row_amount(frm, cdt, cdn); },
	duration_seconds: function(frm, cdt, cdn) { calc_row_amount(frm, cdt, cdn); },
	standard_rate: function(frm, cdt, cdn) { calc_row_amount(frm, cdt, cdn); },
	discount_percentage: function(frm, cdt, cdn) { calc_row_amount(frm, cdt, cdn); },
	event_items_remove: function(frm) { calculate_totals(frm); }
});

// Legacy Ad Proposal Line Item fallback
frappe.ui.form.on('Ad Proposal Line Item', {
	property: function(frm, cdt, cdn) {
		let row = locals[cdt][cdn];
		if (row.property) {
			frappe.call({
				method: 'news_crm.news_crm.doctype.ad_property_standard_rate_master.ad_property_standard_rate_master.get_property_rate',
				args: {
					property_name: row.property,
					media_type: row.media_type || 'Television'
				},
				callback: function(r) {
					let rate = flt(r.message) || 0;
					frappe.model.set_value(cdt, cdn, 'standard_rate', rate);
				}
			});
		}
	}
});

