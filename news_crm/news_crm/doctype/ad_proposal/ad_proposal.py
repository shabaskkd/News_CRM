import frappe
from frappe import _
from frappe.model.document import Document

class AdProposal(Document):
	def before_insert(self):
		self.set_proposal_version()
		self.sync_party_and_media_types()

	def set_proposal_version(self):
		if self.opportunity:
			existing_count = frappe.db.count("Ad Proposal", {
				"opportunity": self.opportunity,
				"name": ["!=", self.name or ""]
			})
			self.proposal_version = f"V{existing_count + 1}"
		elif not self.proposal_version:
			self.proposal_version = "V1"

	def after_insert(self):
		self.update_opportunity_stage()

	def validate(self):
		if not self.proposal_version:
			self.set_proposal_version()
		self.sync_party_and_media_types()
		if self.is_finalized and not self.is_new():
			# Verify if document is locked
			old_doc = self.get_doc_before_save()
			if old_doc and old_doc.is_finalized and old_doc.proposal_status in ["Finalized", "Accepted"]:
				if self.proposal_status not in ["Revised", "Rejected", "Expired"]:
					frappe.throw(_("Finalized / Accepted Proposal '{0}' is locked. To modify, create a Revised Proposal version or reset state.").format(self.name))

		self.calculate_totals()
		self.evaluate_discount_approval()
		self.update_opportunity_stage()

	def on_submit(self):
		if self.proposal_status in ["Draft", "Pending Approval", "Approved"]:
			self.proposal_status = "Sent"
			self.db_set("proposal_status", "Sent")
		self.update_opportunity_stage()

	def sync_party_and_media_types(self):
		if self.opportunity:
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

		if self.get("media_types"):
			self.media_type = ", ".join([m.media_type for m in self.media_types if m.media_type])
		elif self.media_type and not self.get("media_types"):
			self.append("media_types", {"media_type": self.media_type})

	def calculate_totals(self):
		total_rate = 0.0
		total_discount = 0.0

		for item in self.get("items") or []:
			# Item calculation
			qty = item.quantity or 1
			days = item.number_of_days or 1
			spots = item.number_of_spots or 1
			rate = item.standard_rate or 0.0
			disc_pct = item.discount_percentage or 0.0

			item_gross = qty * days * spots * rate
			item_disc = (item_gross * disc_pct) / 100.0
			item_net_rate = rate - (rate * disc_pct / 100.0)
			item_net_amount = item_gross - item_disc

			item.discount_amount = item_disc
			item.net_rate = item_net_rate
			item.amount = item_net_amount

			total_rate += item_gross
			total_discount += item_disc

		if self.get("items"):
			self.total_rate_amount = total_rate
			self.total_discount_amount = total_discount

			if total_rate > 0:
				self.overall_discount_percentage = (total_discount / total_rate) * 100.0
			else:
				self.overall_discount_percentage = 0.0

			tax = self.tax_amount or 0.0
			self.final_amount = (total_rate - total_discount) + tax
		elif not self.final_amount:
			self.final_amount = 0.0

	def evaluate_discount_approval(self):
		"""Evaluates approval hierarchy required based on overall discount percentage"""
		disc_pct = self.overall_discount_percentage or 0.0

		# Fetch matrix limits or standard defaults
		matrix = frappe.db.get_singles_dict("Ad Discount Approval Matrix")
		exec_limit = float(matrix.get("executive_max_discount") or 10.0)
		bu_limit = float(matrix.get("bu_head_max_discount") or 20.0)
		branch_limit = float(matrix.get("branch_head_max_discount") or 30.0)
		region_limit = float(matrix.get("region_head_max_discount") or 40.0)

		if disc_pct <= exec_limit:
			self.approval_level_required = "None"
		elif disc_pct <= bu_limit:
			self.approval_level_required = "BU Head"
		elif disc_pct <= branch_limit:
			self.approval_level_required = "Branch Head"
		elif disc_pct <= region_limit:
			self.approval_level_required = "Region Head"
		else:
			self.approval_level_required = "CEO"

		if self.approval_level_required != "None" and self.proposal_status == "Draft":
			self.proposal_status = "Pending Approval"

	def update_opportunity_stage(self):
		if self.opportunity:
			frappe.db.set_value("Opportunity", self.opportunity, "status", "Proposal Sent")
			if self.proposal_status in ["Finalized", "Accepted"]:
				self.is_finalized = 1

@frappe.whitelist()
def get_next_proposal_version(opportunity):
	if not opportunity:
		return "V1"
	existing_count = frappe.db.count("Ad Proposal", {"opportunity": opportunity})
	return f"V{existing_count + 1}"
