frappe.ui.form.on('Ad Proposal', {
	refresh: function(frm) {
		if (frm.doc.is_finalized || frm.doc.docstatus === 1) {
			frm.set_read_only();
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
				if (opp.company) frm.set_value('company', opp.company);
				if (opp.party_type) frm.set_value('party_type', opp.party_type);
				if (opp.marketing_client) frm.set_value('client', opp.marketing_client);
				if (opp.marketing_agency) frm.set_value('agency', opp.marketing_agency);
				if (opp.customer) frm.set_value('customer', opp.customer);
				else if (opp.party_name) frm.set_value('customer', opp.party_name);

				if (opp.executive) frm.set_value('executive', opp.executive);
				if (opp.media_type) frm.set_value('media_type', opp.media_type);

				if (opp.media_types && opp.media_types.length) {
					frm.clear_table('media_types');
					opp.media_types.forEach(m => {
						let row = frm.add_child('media_types');
						row.media_type = m.media_type;
					});
					frm.refresh_field('media_types');
				}
			});
		}
	},
	client: function(frm) {
		if (frm.doc.party_type === 'Client' && frm.doc.client) {
			frm.set_value('customer', frm.doc.client);
		}
	},
	agency: function(frm) {
		if (frm.doc.party_type === 'Agency' && frm.doc.agency) {
			frm.set_value('customer', frm.doc.agency);
		}
	}
});

frappe.ui.form.on('Ad Proposal Line Item', {
	property: function(frm, cdt, cdn) {
		let row = locals[cdt][cdn];
		if (row.property) {
			frappe.db.get_value('Ad Property Master', row.property, ['media_type', 'standard_rate'], (r) => {
				if (r) {
					frappe.model.set_value(cdt, cdn, 'media_type', r.media_type);
					frappe.model.set_value(cdt, cdn, 'standard_rate', r.standard_rate);
				}
			});
		}
	}
});
