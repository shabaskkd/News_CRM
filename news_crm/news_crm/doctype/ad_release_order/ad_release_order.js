frappe.ui.form.on('Ad Release Order', {
	setup: function(frm) {
		frm.set_query('taxes_and_charges', function() {
			return {
				filters: {
					company: frm.doc.company || ''
				}
			};
		});
	},
	refresh: function(frm) {
		frm.set_query('taxes_and_charges', function() {
			return {
				filters: {
					company: frm.doc.company || ''
				}
			};
		});

		if (frm.doc.docstatus === 1) {
			frm.set_read_only();
			frm.add_custom_button(__('Create Booking Order (BO)'), function() {
				frappe.model.with_doctype('Ad Booking Order', function() {
					let bo = frappe.model.get_new_doc('Ad Booking Order');
					bo.opportunity = frm.doc.opportunity;
					bo.release_order = frm.doc.name;
					bo.proposal_reference = frm.doc.proposal_reference;
					bo.party_type = frm.doc.party_type;
					bo.client = frm.doc.client;
					bo.agency = frm.doc.agency;
					bo.customer = frm.doc.customer;
					if (frm.doc.executives && frm.doc.executives.length) {
						bo.executive = frm.doc.executives[0].executive;
					}
					bo.total_bo_amount = frm.doc.grand_total || frm.doc.total_ro_amount;
					if (frm.doc.items && frm.doc.items.length) {
						let unique_platforms = [...new Set(frm.doc.items.map(i => i.platform).filter(Boolean))];
						unique_platforms.forEach(pl => {
							let row = frappe.model.add_child(bo, 'platform');
							row.platform = pl;
						});
					}
					frappe.set_route('Form', 'Ad Booking Order', bo.name);
				});
			}, __('Create'));
		} else {
			if (frm.doc.items && frm.doc.items.length) {
				calculate_totals(frm);
			}
		}
	},
	company: function(frm) {
		frm.set_query('taxes_and_charges', function() {
			return {
				filters: {
					company: frm.doc.company || ''
				}
			};
		});
	},
	agency: function(frm) {
		if (frm.doc.agency) {
			frappe.db.get_value('Customer', { customer_name: frm.doc.agency }, 'name').then(r => {
				if (r && r.message && r.message.name) {
					frm.set_value('customer', r.message.name);
				} else {
					frappe.db.get_value('Customer', frm.doc.agency, 'name').then(r2 => {
						if (r2 && r2.message && r2.message.name) {
							frm.set_value('customer', r2.message.name);
						}
					});
				}
			});
		}
	},
	client: function(frm) {
		if (frm.doc.client && (frm.doc.bill_to === 'Client' || !frm.doc.agency)) {
			frappe.db.get_value('Customer', { customer_name: frm.doc.client }, 'name').then(r => {
				if (r && r.message && r.message.name) {
					frm.set_value('customer', r.message.name);
				} else {
					frappe.db.get_value('Customer', frm.doc.client, 'name').then(r2 => {
						if (r2 && r2.message && r2.message.name) {
							frm.set_value('customer', r2.message.name);
						}
					});
				}
			});
		}
	},
	customer: function(frm) {
		if (frm.doc.customer) {
			frappe.db.get_value('Customer', frm.doc.customer, 'gst_category').then(r => {
				if (r && r.message && r.message.gst_category) {
					frm.set_value('gst_category', r.message.gst_category);
				}
			});
		}
	},
	taxes_and_charges: function(frm) {
		if (frm.doc.taxes_and_charges) {
			frappe.call({
				method: 'news_crm.news_crm.doctype.ad_release_order.ad_release_order.get_tax_template_details',
				args: { taxes_and_charges: frm.doc.taxes_and_charges },
				callback: function(r) {
					if (r && r.message) {
						frm.clear_table('taxes');
						r.message.forEach(t => {
							let row = frm.add_child('taxes');
							row.charge_type = t.charge_type;
							row.row_id = t.row_id;
							row.account_head = t.account_head;
							row.description = t.description;
							row.rate = t.rate;
							row.cost_center = t.cost_center;
						});
						frm.refresh_field('taxes');
						calculate_totals(frm);
					}
				}
			});
		} else {
			frm.clear_table('taxes');
			frm.refresh_field('taxes');
			calculate_totals(frm);
		}
	},
	proposal_reference: function(frm) {
		if (frm.doc.proposal_reference) {
			frappe.db.get_doc('Ad Proposal', frm.doc.proposal_reference).then(prop => {
				if (prop.company) frm.set_value('company', prop.company);
				if (prop.opportunity) frm.set_value('opportunity', prop.opportunity);
				if (prop.party_type) frm.set_value('party_type', prop.party_type);
				if (prop.client) frm.set_value('client', prop.client);
				if (prop.agency) frm.set_value('agency', prop.agency);
				if (prop.customer) frm.set_value('customer', prop.customer);

				// Executives table
				if (!frm.doc.executives || !frm.doc.executives.length) {
					if (prop.executive) {
						frm.clear_table('executives');
						frappe.call({
							method: 'news_crm.news_crm.doctype.ad_release_order.ad_release_order.get_executive_details',
							args: { executive: prop.executive },
							callback: function(res) {
								let ex_row = frm.add_child('executives');
								ex_row.executive = prop.executive;
								ex_row.office_unit = (res && res.message && res.message.office_unit) || '';
								ex_row.percentage = 100.0;
								frm.refresh_field('executives');
								calculate_totals(frm);
							}
						});
					}
				}

				// Platform Total Income items table
				if (!frm.doc.items || !frm.doc.items.length) {
					frm.clear_table('items');
					let platform_totals = {};

					// TV
					let tv_sum = 0.0;
					(prop.tv_items || []).forEach(it => {
						tv_sum += flt(it.amount || (flt(it.quantity || 1) * flt(it.net_rate || it.standard_rate || 0)));
					});
					if (tv_sum > 0) platform_totals['Time Sales'] = tv_sum;

					// Digital
					(prop.digital_items || []).forEach(it => {
						let pl = it.platform || 'Digital Sales';
						let amt = flt(it.amount || (flt(it.quantity || 1) * flt(it.net_rate || it.standard_rate || 0)));
						platform_totals[pl] = (platform_totals[pl] || 0.0) + amt;
					});

					// Event
					let event_sum = 0.0;
					(prop.event_items || []).forEach(it => {
						event_sum += flt(it.amount || (flt(it.quantity || 1) * flt(it.net_rate || it.standard_rate || 0)));
					});
					if (event_sum > 0) platform_totals['Event'] = event_sum;

					// Line items
					(prop.items || []).forEach(it => {
						let pl = 'Digital Sales';
						let amt = flt(it.amount || (flt(it.quantity || 1) * flt(it.net_rate || it.standard_rate || 0)));
						platform_totals[pl] = (platform_totals[pl] || 0.0) + amt;
					});

					Object.keys(platform_totals).forEach(pl => {
						let row = frm.add_child('items');
						row.platform = pl;
						row.amount = platform_totals[pl];
						row.description = `Total income for ${pl}`;
					});
					frm.refresh_field('items');
				}

				if (prop.customer) {
					frappe.db.get_value('Customer', prop.customer, 'gst_category').then(r => {
						if (r && r.message && r.message.gst_category) {
							frm.set_value('gst_category', r.message.gst_category);
						}
					});
				}

				calculate_totals(frm);
			});
		}
	},
	opportunity: function(frm) {
		if (frm.doc.opportunity && !frm.doc.proposal_reference) {
			frappe.db.get_doc('Opportunity', frm.doc.opportunity).then(opp => {
				if (opp.company) frm.set_value('company', opp.company);
				if (opp.party_type) frm.set_value('party_type', opp.party_type);
				if (opp.marketing_client) frm.set_value('client', opp.marketing_client);
				if (opp.marketing_agency) frm.set_value('agency', opp.marketing_agency);
				if (opp.customer) frm.set_value('customer', opp.customer);
				else if (opp.party_name) frm.set_value('customer', opp.party_name);

				if (!frm.doc.executives || !frm.doc.executives.length) {
					if (opp.executive) {
						frm.clear_table('executives');
						frappe.call({
							method: 'news_crm.news_crm.doctype.ad_release_order.ad_release_order.get_executive_details',
							args: { executive: opp.executive },
							callback: function(res) {
								let ex_row = frm.add_child('executives');
								ex_row.executive = opp.executive;
								ex_row.office_unit = (res && res.message && res.message.office_unit) || opp.office_unit || '';
								ex_row.percentage = 100.0;
								frm.refresh_field('executives');
								calculate_totals(frm);
							}
						});
					}
				}

				let cust = opp.customer || opp.party_name;
				if (cust) {
					frappe.db.get_value('Customer', cust, 'gst_category').then(r => {
						if (r && r.message && r.message.gst_category) {
							frm.set_value('gst_category', r.message.gst_category);
						}
					});
				}
			});
		}
	}
});

// Ad Release Order Item (Platform Total Income) Handlers
frappe.ui.form.on('Ad Release Order Item', {
	amount: function(frm) {
		calculate_totals(frm);
	},
	items_add: function(frm) {
		calculate_totals(frm);
	},
	items_remove: function(frm) {
		calculate_totals(frm);
	}
});

// Ad Release Order Executive Handlers
frappe.ui.form.on('Ad Release Order Executive', {
	executive: function(frm, cdt, cdn) {
		let row = locals[cdt][cdn];
		if (row.executive) {
			frappe.call({
				method: 'news_crm.news_crm.doctype.ad_release_order.ad_release_order.get_executive_details',
				args: { executive: row.executive },
				callback: function(r) {
					if (r && r.message) {
						if (r.message.office_unit && !row.office_unit) {
							frappe.model.set_value(cdt, cdn, 'office_unit', r.message.office_unit);
						}
					}
					calculate_totals(frm);
				}
			});
		}
	},
	office_unit: function(frm) {
		calculate_totals(frm);
	},
	percentage: function(frm) {
		calculate_totals(frm);
	},
	executives_add: function(frm) {
		calculate_totals(frm);
	},
	executives_remove: function(frm) {
		calculate_totals(frm);
	}
});

// Sales Taxes and Charges Child Table Handlers
frappe.ui.form.on('Sales Taxes and Charges', {
	rate: function(frm) {
		calculate_totals(frm);
	},
	tax_amount: function(frm) {
		calculate_totals(frm, false);
	},
	charge_type: function(frm) {
		calculate_totals(frm);
	},
	taxes_remove: function(frm) {
		calculate_totals(frm);
	}
});

function calculate_totals(frm, recompute_tax_amounts = true) {
	let net_total = 0.0;
	(frm.doc.items || []).forEach(row => {
		let amt = Math.round((flt(row.amount) || 0.0) * 100) / 100;
		row.amount = amt;
		net_total += amt;
	});
	net_total = Math.round(net_total * 100) / 100;
	frm.set_value('net_total', net_total);

	let total_tax = 0.0;
	(frm.doc.taxes || []).forEach(row => {
		let rate = flt(row.rate) || 0.0;
		let charge_type = row.charge_type || 'On Net Total';
		if (recompute_tax_amounts) {
			if (charge_type === 'On Net Total') {
				row.tax_amount = Math.round(net_total * (rate / 100.0) * 100) / 100;
			} else if (charge_type === 'Actual') {
				row.tax_amount = Math.round(rate * 100) / 100;
			} else {
				row.tax_amount = Math.round(net_total * (rate / 100.0) * 100) / 100;
			}
		}
		row.total = Math.round((net_total + flt(row.tax_amount)) * 100) / 100;
		total_tax += flt(row.tax_amount);
	});
	total_tax = Math.round(total_tax * 100) / 100;
	frm.set_value('total_taxes_and_charges', total_tax);

	let grand_total = Math.round((net_total + total_tax) * 100) / 100;
	frm.set_value('grand_total', grand_total);
	if (frm.doc.items && frm.doc.items.length) {
		frm.set_value('total_ro_amount', grand_total);
	}

	// Calculate executive allocations
	let base_amount = grand_total || net_total || flt(frm.doc.total_ro_amount) || 0.0;
	(frm.doc.executives || []).forEach(row => {
		let pct = flt(row.percentage) || 100.0;
		row.allocated_amount = Math.round(base_amount * (pct / 100.0) * 100) / 100;
	});
	frm.refresh_field('executives');
}
