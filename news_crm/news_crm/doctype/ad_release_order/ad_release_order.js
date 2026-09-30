frappe.ui.form.on('Ad Release Order', {
	proposal_reference: function(frm) {
		if (frm.doc.proposal_reference) {
			frappe.db.get_value('Ad Proposal', frm.doc.proposal_reference,
				['opportunity', 'customer', 'agency', 'client', 'executive', 'final_amount'], (r) => {
					if (r) {
						frm.set_value('opportunity', r.opportunity);
						frm.set_value('customer', r.customer);
						frm.set_value('agency', r.agency);
						frm.set_value('client', r.client);
						frm.set_value('executive', r.executive);
						frm.set_value('total_ro_amount', r.final_amount);
					}
				});
		}
	}
});
