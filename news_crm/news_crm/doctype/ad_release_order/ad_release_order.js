frappe.ui.form.on('Ad Release Order', {
	refresh: function(frm) {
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
					bo.executive = frm.doc.executive;
					bo.total_bo_amount = frm.doc.total_ro_amount;
					if (frm.doc.media_types && frm.doc.media_types.length) {
						frm.doc.media_types.forEach(m => {
							let row = frappe.model.add_child(bo, 'media_types');
							row.media_type = m.media_type;
						});
					}
					frappe.set_route('Form', 'Ad Booking Order', bo.name);
				});
			}, __('Create'));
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
				if (prop.executive) frm.set_value('executive', prop.executive);
				if (prop.final_amount) frm.set_value('total_ro_amount', prop.final_amount);

				if (prop.media_types && prop.media_types.length) {
					frm.clear_table('media_types');
					prop.media_types.forEach(m => {
						let row = frm.add_child('media_types');
						row.media_type = m.media_type;
					});
					frm.refresh_field('media_types');
				}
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

				if (opp.executive) frm.set_value('executive', opp.executive);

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
