# Copyright (c) 2026, shabas and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

class Executive(Document):
	def autoname(self):
		if self.employee and not self.executive_name:
			self.executive_name = frappe.db.get_value("Employee", self.employee, "employee_name") or self.employee
		if self.executive_name:
			self.name = self.executive_name

	def validate(self):
		if self.employee:
			emp_name = frappe.db.get_value("Employee", self.employee, "employee_name")
			if emp_name:
				self.executive_name = emp_name
