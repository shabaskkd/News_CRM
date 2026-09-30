import frappe
from frappe.model.document import Document

class AdProposalNegotiation(Document):
	def on_submit(self):
		if self.proposal_version:
			frappe.db.set_value("Ad Proposal", self.proposal_version, "proposal_status", "Under Negotiation")
			frappe.db.set_value("Opportunity", self.opportunity, "status", "Warm")
