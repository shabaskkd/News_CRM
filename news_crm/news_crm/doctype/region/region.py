# Copyright (c) 2026, Shabas Ahammed (shabaseravannur3@gmail.com) and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

class Region(Document):
	def autoname(self):
		if getattr(self, "region_name", None):
			self.name = self.region_name.strip()
		elif getattr(self, "region", None):
			self.name = self.region.strip()

	def validate(self):
		self.validate_companies()

	def validate_companies(self):
		seen_companies = set()
		for row in self.get("companies") or []:
			if not row.company:
				continue
			
			comp = row.company.strip()
			if comp in seen_companies:
				frappe.throw(
					_("Company {0} is added multiple times in this Region.").format(frappe.bold(comp)),
					title=_("Duplicate Company in Region")
				)
			seen_companies.add(comp)

			# Check if company is already assigned to any other existing Region
			existing = frappe.db.sql(
				"""
				SELECT rc.parent as region_name, rc.company
				FROM `tabRegion Company` rc
				INNER JOIN `tabRegion` r ON r.name = rc.parent
				WHERE rc.company = %s 
				  AND rc.parent != %s
				LIMIT 1
				""",
				(comp, self.name),
				as_dict=True
			)
			if existing:
				other_region = existing[0].region_name
				frappe.throw(
					_("Company {0} is already assigned to Region {1}. A company cannot belong to more than one region.")
					.format(frappe.bold(comp), frappe.bold(other_region)),
					title=_("Company Already Assigned")
				)
