import frappe
from frappe import _
from frappe.model.document import Document

class AdReleaseOrder(Document):
	def before_insert(self):
		self.sync_party_and_media_types()

	def validate(self):
		self.sync_party_and_media_types()
		self.update_opportunity_stage()

	def sync_party_and_media_types(self):
		if self.proposal_reference:
			prop = frappe.db.get_value("Ad Proposal", self.proposal_reference, ["opportunity", "party_type", "client", "agency", "customer", "executive", "final_amount", "company"], as_dict=True)
			if prop:
				if not self.company and prop.get("company"):
					self.company = prop.company
				if not self.opportunity and prop.opportunity:
					self.opportunity = prop.opportunity
				if not self.party_type and prop.party_type:
					self.party_type = prop.party_type
				if not self.client and prop.client:
					self.client = prop.client
				if not self.agency and prop.agency:
					self.agency = prop.agency
				if not self.customer and prop.customer:
					self.customer = prop.customer
				if not self.executive and prop.executive:
					self.executive = prop.executive
				if not self.total_ro_amount and prop.final_amount:
					self.total_ro_amount = prop.final_amount

			if not self.get("media_types"):
				prop_doc = frappe.get_doc("Ad Proposal", self.proposal_reference)
				for mt in prop_doc.get("media_types", []):
					self.append("media_types", {"media_type": mt.media_type})

		elif self.opportunity:
			opp = frappe.db.get_value("Opportunity", self.opportunity, ["party_type", "marketing_client", "marketing_agency", "customer", "party_name", "executive", "company"], as_dict=True)
			if opp:
				if not self.company and opp.get("company"):
					self.company = opp.company
				if not self.party_type and opp.get("party_type"):
					self.party_type = opp.party_type
				if not self.client and opp.get("marketing_client"):
					self.client = opp.marketing_client
				if not self.agency and opp.get("marketing_agency"):
					self.agency = opp.marketing_agency
				if not self.customer:
					self.customer = opp.get("customer") or opp.get("party_name")
				if not self.executive and opp.get("executive"):
					self.executive = opp.executive

			if not self.get("media_types"):
				opp_doc = frappe.get_doc("Opportunity", self.opportunity)
				for mt in opp_doc.get("media_types", []):
					self.append("media_types", {"media_type": mt.media_type})

		if self.party_type == "Client" and self.client:
			self.customer = self.client
		elif self.party_type == "Agency" and self.agency:
			self.customer = self.agency

	def after_insert(self):
		self.update_opportunity_stage()

	def on_update(self):
		self.update_opportunity_stage()

	def on_submit(self):
		if self.ro_status in ["Draft", "Pending Verification"]:
			self.ro_status = "Approved"
			self.db_set("ro_status", "Approved")
		self.update_opportunity_stage()

	def update_opportunity_stage(self):
		if self.opportunity:
			frappe.db.set_value("Opportunity", self.opportunity, "status", "RO Received")
