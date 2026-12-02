# Copyright (c) 2026, Shabas Ahammed (shabaseravannur3@gmail.com) and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

class OfficeUnit(Document):
	def autoname(self):
		if self.office_unit_name:
			self.name = self.office_unit_name.strip()

	def validate(self):
		if self.branch and not self.region:
			self.region = frappe.db.get_value("Branch", self.branch, "region")
