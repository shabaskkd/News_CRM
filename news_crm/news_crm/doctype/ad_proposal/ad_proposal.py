import frappe
from frappe import _
from frappe.model.document import Document

class AdProposal(Document):
	def validate(self):
		if self.is_finalized and not self.is_new():
			# Verify if document is locked
			old_doc = self.get_doc_before_save()
			if old_doc and old_doc.is_finalized and old_doc.proposal_status in ["Finalized", "Accepted"]:
				if self.proposal_status not in ["Revised", "Rejected", "Expired"]:
					frappe.throw(_("Finalized / Accepted Proposal '{0}' is locked. To modify, create a Revised Proposal version or reset state.").format(self.name))

		self.calculate_totals()
		self.evaluate_discount_approval()
		self.update_opportunity_stage()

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

		self.total_rate_amount = total_rate
		self.total_discount_amount = total_discount

		if total_rate > 0:
			self.overall_discount_percentage = (total_discount / total_rate) * 100.0
		else:
			self.overall_discount_percentage = 0.0

		tax = self.tax_amount or 0.0
		self.final_amount = (total_rate - total_discount) + tax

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
			if self.proposal_status == "Sent":
				frappe.db.set_value("Opportunity", self.opportunity, "status", "Proposal Sent")
			elif self.proposal_status in ["Finalized", "Accepted"]:
				self.is_finalized = 1
