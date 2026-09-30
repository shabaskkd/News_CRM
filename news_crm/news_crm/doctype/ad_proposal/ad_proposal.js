frappe.ui.form.on('Ad Proposal', {
	refresh: function(frm) {
		if (frm.doc.is_finalized) {
			frm.set_read_only();
		}

		if (!frm.is_new() && !frm.doc.is_finalized) {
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
			frappe.db.get_value('Opportunity', frm.doc.opportunity, ['party_name', 'media_type'], (r) => {
				if (r) {
					frm.set_value('customer', r.party_name);
					frm.set_value('media_type', r.media_type);
				}
			});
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
