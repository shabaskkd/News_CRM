# Copyright (c) 2026, shabas and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

class Region(Document):
	def autoname(self):
		if getattr(self, "region_name", None):
			self.name = self.region_name.strip()
		elif getattr(self, "region", None):
			self.name = self.region.strip()
