import frappe
from frappe import _
from frappe.model.document import Document

class AdBookingOrder(Document):
	def before_insert(self):
		self.sync_details_from_references()

	def validate(self):
		self.sync_details_from_references()
		self.update_opportunity_stage()

	def sync_details_from_references(self):
		if self.release_order:
			ro = frappe.db.get_value("Ad Release Order", self.release_order, [
				"opportunity", "proposal_reference", "party_type", "client", "agency", 
				"customer", "executive", "total_ro_amount"
			], as_dict=True)
			if ro:
				if not self.opportunity and ro.opportunity:
					self.opportunity = ro.opportunity
				if not self.proposal_reference and ro.proposal_reference:
					self.proposal_reference = ro.proposal_reference
				if not self.party_type and ro.party_type:
					self.party_type = ro.party_type
				if not self.client and ro.client:
					self.client = ro.client
				if not self.agency and ro.agency:
					self.agency = ro.agency
				if not self.customer and ro.customer:
					self.customer = ro.customer
				if not self.executive and ro.executive:
					self.executive = ro.executive
				if not self.total_bo_amount and ro.total_ro_amount:
					self.total_bo_amount = ro.total_ro_amount

			if not self.get("platform"):
				ro_doc = frappe.get_doc("Ad Release Order", self.release_order)
				if getattr(ro_doc, "platform", None):
					for p in ro_doc.platform:
						self.append("platform", {"platform": p.platform})

		elif self.proposal_reference:
			prop = frappe.db.get_value("Ad Proposal", self.proposal_reference, [
				"opportunity", "party_type", "client", "agency", "customer", "executive", "final_amount"
			], as_dict=True)
			if prop:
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
				if not self.total_bo_amount and prop.final_amount:
					self.total_bo_amount = prop.final_amount

			if not self.get("platform"):
				prop_doc = frappe.get_doc("Ad Proposal", self.proposal_reference)
				if getattr(prop_doc, "platform", None):
					for p in prop_doc.platform:
						self.append("platform", {"platform": p.platform})

		elif self.opportunity:
			opp = frappe.db.get_value("Opportunity", self.opportunity, [
				"party_type", "marketing_client", "marketing_agency", "customer", "party_name", "executive"
			], as_dict=True)
			if opp:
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

			if not self.get("platform"):
				opp_doc = frappe.get_doc("Opportunity", self.opportunity)
				if getattr(opp_doc, "platform", None):
					for p in opp_doc.platform:
						self.append("platform", {"platform": p.platform})

		# Only assign customer if an actual ERPNext Customer exists
		party = self.client if self.party_type == "Client" else self.agency
		if party and frappe.db.exists("Customer", party):
			self.customer = party
		elif self.customer and not frappe.db.exists("Customer", self.customer):
			self.customer = None

	@property
	def media_types(self):
		return ", ".join([p.platform for p in self.get("platform", []) if getattr(p, "platform", None)])

	@property
	def media_type(self):
		return self.media_types

	def on_update(self):
		self.update_opportunity_stage()

	def on_submit(self):
		self.bo_status = "Confirmed"
		self.db_set("bo_status", "Confirmed")
		self.update_opportunity_stage()

	def update_opportunity_stage(self):
		if self.opportunity:
			# When BO is created or confirmed, Opportunity is Closed Won
			frappe.db.set_value("Opportunity", self.opportunity, "status", "Closed Won")
