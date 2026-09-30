# Copyright (c) 2026, shabas and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, get_datetime, nowdate

class SalesMeetingRegister(Document):
	def validate(self):
		self.set_employee_from_executive()
		self.calculate_trip_metrics()
		self.update_opportunity_stage()

	def set_employee_from_executive(self):
		"""Auto-fetch Employee ID from Executive master"""
		if self.executive:
			emp = frappe.db.get_value("Executive", self.executive, "employee")
			if emp:
				self.employee = emp
		elif self.opportunity:
			opp_exec = frappe.db.get_value("Opportunity", self.opportunity, "executive")
			if opp_exec:
				self.executive = opp_exec
				emp = frappe.db.get_value("Executive", opp_exec, "employee")
				if emp:
					self.employee = emp

	def calculate_trip_metrics(self):
		"""Calculate Total Distance, Total Hours, and K.M Charge"""
		# 1. Distance calculation from Odometer readings
		if self.starting_km is not None and self.ending_km is not None:
			if flt(self.ending_km) >= flt(self.starting_km):
				self.total_distance = flt(self.ending_km) - flt(self.starting_km)

		# 2. Total Hours calculation from Datetime fields
		if self.starting_date_and_time and self.ending_date_and_time:
			start = get_datetime(self.starting_date_and_time)
			end = get_datetime(self.ending_date_and_time)
			if end >= start:
				diff_seconds = (end - start).total_seconds()
				self.total_hours = round(diff_seconds / 3600.0, 2)

		# 3. K.M Charge rate determination
		if not flt(self.km_charge):
			if (self.travel_type or "").upper() == "BIKE":
				self.km_charge = 5.0
			else:
				self.km_charge = 10.0

	def update_opportunity_stage(self):
		if self.opportunity and self.outcome and frappe.db.exists("Ad Activity Outcome Master", self.outcome):
			result_status = frappe.db.get_value("Ad Activity Outcome Master", self.outcome, "default_stage")
			if result_status:
				frappe.db.set_value("Opportunity", self.opportunity, "status", result_status)

	def on_submit(self):
		"""Create Journal Entry (JV) upon workflow submission for travel claims"""
		if self.activity_type == "Offline Meeting" and flt(self.total_distance) > 0:
			self.create_travel_claim_journal_entry()

	def create_travel_claim_journal_entry(self):
		"""Generate Journal Entry for travel claim using resolved Employee"""
		if getattr(self, "journal_entry", None):
			return

		company = self.company or frappe.db.get_single_value("Global Defaults", "default_company")
		rate = flt(self.km_charge) or 10.0
		total_claim = round(flt(self.total_distance) * rate, 2)
		if total_claim <= 0:
			return

		payable_account = frappe.db.get_value("Company", company, "default_payable_account")
		expense_account = frappe.db.get_value("Company", company, "default_expense_account")

		if not payable_account:
			payable_account = frappe.db.get_value("Account", {"company": company, "account_type": "Payable", "is_group": 0}, "name")
		if not expense_account:
			expense_account = frappe.db.get_value("Account", {"company": company, "account_type": "Expense Account", "is_group": 0}, "name")

		if not payable_account or not expense_account:
			return

		je = frappe.new_doc("Journal Entry")
		je.voucher_type = "Journal Entry"
		je.posting_date = nowdate()
		je.company = company
		je.user_remark = f"Travel Allowance Claim for Sales Meeting {self.name} - Executive: {self.executive} (Employee: {self.employee})"
		
		je.append("accounts", {
			"account": expense_account,
			"debit_in_account_currency": total_claim,
			"credit_in_account_currency": 0
		})
		
		account_dict = {
			"account": payable_account,
			"debit_in_account_currency": 0,
			"credit_in_account_currency": total_claim
		}
		if self.employee:
			account_dict["party_type"] = "Employee"
			account_dict["party"] = self.employee

		je.append("accounts", account_dict)
		je.insert(ignore_permissions=True)
		je.submit()

		self.db_set("journal_entry", je.name)
		frappe.msgprint(_("Journal Entry {0} created for Travel Claim ₹{1}").format(je.name, total_claim))
