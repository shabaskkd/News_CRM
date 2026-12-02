# Copyright (c) 2026, Shabas Ahammed (shabaseravannur3@gmail.com) and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

class Executive(Document):
	def autoname(self):
		if not getattr(self, "party_type", None):
			self.party_type = "Employee"

		if self.party_type == "Supplier":
			if self.supplier and not self.executive_name:
				self.executive_name = frappe.db.get_value("Supplier", self.supplier, "supplier_name") or self.supplier
		else:
			if self.employee and not self.executive_name:
				self.executive_name = frappe.db.get_value("Employee", self.employee, "employee_name") or self.employee

		if self.executive_name:
			self.name = self.executive_name

	def validate(self):
		if not getattr(self, "party_type", None):
			self.party_type = "Employee"

		if self.party_type == "Supplier":
			self.employee = None
			if self.supplier:
				supp_name = frappe.db.get_value("Supplier", self.supplier, "supplier_name")
				self.executive_name = supp_name or self.supplier
		else:
			self.supplier = None
			if self.employee:
				emp_name = frappe.db.get_value("Employee", self.employee, "employee_name")
				self.executive_name = emp_name or self.employee

@frappe.whitelist()
def get_current_user_executive():
	"""Fetch Executive linked to the logged-in user via Employee"""
	user = frappe.session.user
	if not user or user == "Guest":
		return None
	emp = frappe.db.get_value("Employee", {"user_id": user}, "name")
	if emp:
		exec_name = frappe.db.get_value("Executive", {"employee": emp, "party_type": "Employee", "disabled": 0}, "name")
		if not exec_name:
			exec_name = frappe.db.get_value("Executive", {"employee": emp, "disabled": 0}, "name")
		if exec_name:
			return exec_name
	return None
