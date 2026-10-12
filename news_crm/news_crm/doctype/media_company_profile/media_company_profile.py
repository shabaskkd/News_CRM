import frappe
from frappe.model.document import Document

class MediaCompanyProfile(Document):
	def validate(self):
		if self.is_default:
			# Unset other defaults if this one is default
			frappe.db.sql("""
				UPDATE `tabMedia Company Profile`
				SET is_default = 0
				WHERE name != %s
			""", (self.name or ""))
