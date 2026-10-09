import frappe
from frappe.model.document import Document

class AdActivityOutcomeMaster(Document):
	def validate(self):
		if self.outcome_name:
			self.outcome_name = self.outcome_name.strip()
		# If user didn't specify a mapped stage or it defaulted to Cold, default to the outcome name itself
		if (not self.default_stage or self.default_stage == "Cold") and self.outcome_name != "Cold":
			self.default_stage = self.outcome_name

	def on_update(self):
		from news_crm.news_crm.customer_validation import sync_opportunity_status_options
		sync_opportunity_status_options(self.default_stage or self.outcome_name)

	def on_trash(self):
		from news_crm.news_crm.customer_validation import sync_opportunity_status_options
		sync_opportunity_status_options()
