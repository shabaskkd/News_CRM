import frappe
from frappe import _
from frappe.model.document import Document

class AdReleaseOrder(Document):
	def validate(self):
		self.update_opportunity_stage()

	def on_update(self):
		self.update_opportunity_stage()

	def update_opportunity_stage(self):
		if self.opportunity and self.ro_status in ["Verified", "Approved"]:
			frappe.db.set_value("Opportunity", self.opportunity, "status", "RO Received")
