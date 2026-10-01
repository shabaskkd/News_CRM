# Copyright (c) 2026, shabas and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, get_datetime, nowdate

class SalesMeetingRegister(Document):
	def before_insert(self):
		self.sync_party_and_customer()
		self.set_employee_from_executive()

	def validate(self):
		self.sync_party_and_customer()
		self.set_employee_from_executive()
		self.calculate_trip_metrics()
		self.update_opportunity_stage()

	def sync_party_and_customer(self):
		"""Sync client/agency with customer and fetch from Opportunity if missing"""
		if self.opportunity:
			opp = frappe.db.get_value("Opportunity", self.opportunity, ["party_type", "marketing_client", "marketing_agency", "customer", "party_name", "executive"], as_dict=True)
			if opp:
				if not self.party_type and opp.get("party_type"):
					self.party_type = opp.party_type
				if not self.client and opp.get("marketing_client"):
					self.client = opp.marketing_client
				if not self.agency and opp.get("marketing_agency"):
					self.agency = opp.marketing_agency
				if not self.customer:
					self.customer = opp.get("customer") or opp.get("party_name")
				if not self.executive and opp.get("executive"):
					self.executive = opp.executive

			if not self.get("media_types"):
				opp_doc = frappe.get_doc("Opportunity", self.opportunity)
				for mt in opp_doc.get("media_types", []):
					self.append("media_types", {"media_type": mt.media_type})

		if self.party_type == "Client" and self.client:
			self.customer = self.client
		elif self.party_type == "Agency" and self.agency:
			self.customer = self.agency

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
		if not self.opportunity:
			return

		# Determine the latest created meeting outcome for this opportunity
		filter_sql = "AND name != %s" if getattr(self, "name", None) else ""
		params = [self.opportunity, self.name] if getattr(self, "name", None) else [self.opportunity]

		latest_in_db = frappe.db.sql(f"""
			SELECT name, outcome, creation
			FROM `tabSales Meeting Register`
			WHERE opportunity = %s {filter_sql} AND docstatus < 2
			ORDER BY creation DESC
			LIMIT 1
		""", tuple(params), as_dict=True)

		target_outcome = self.outcome
		if latest_in_db:
			self_creation = str(getattr(self, "creation", "") or "")
			db_creation = str(latest_in_db[0].creation or "")
			if self_creation and db_creation and db_creation > self_creation and latest_in_db[0].outcome:
				target_outcome = latest_in_db[0].outcome
			elif not target_outcome and latest_in_db[0].outcome:
				target_outcome = latest_in_db[0].outcome

		if target_outcome:
			target_status = target_outcome
			if frappe.db.exists("Ad Activity Outcome Master", target_outcome):
				st = frappe.db.get_value("Ad Activity Outcome Master", target_outcome, "default_stage")
				if st:
					target_status = st

			frappe.db.set_value("Opportunity", self.opportunity, "status", target_status)
		else:
			frappe.db.set_value("Opportunity", self.opportunity, "status", "Cold")

	def on_update(self):
		self.update_opportunity_stage()

	def on_cancel(self):
		self.update_opportunity_stage_from_remaining()
		if getattr(self, "journal_entry", None):
			try:
				je_status = frappe.db.get_value("Journal Entry", self.journal_entry, "docstatus")
				if je_status == 1:
					je_doc = frappe.get_doc("Journal Entry", self.journal_entry)
					je_doc.cancel()
			except Exception as e:
				frappe.log_error(f"Error cancelling JV {self.journal_entry}: {e}")

	def on_trash(self):
		self.update_opportunity_stage_from_remaining()

	def update_opportunity_stage_from_remaining(self):
		if not self.opportunity:
			return
		latest_meeting = frappe.db.sql("""
			SELECT name, outcome, creation
			FROM `tabSales Meeting Register`
			WHERE opportunity = %s AND name != %s AND docstatus < 2
			ORDER BY creation DESC
			LIMIT 1
		""", (self.opportunity, self.name), as_dict=True)

		if latest_meeting and latest_meeting[0].outcome:
			target_outcome = latest_meeting[0].outcome
			st = frappe.db.get_value("Ad Activity Outcome Master", target_outcome, "default_stage") or target_outcome
			frappe.db.set_value("Opportunity", self.opportunity, "status", st)
		else:
			frappe.db.set_value("Opportunity", self.opportunity, "status", "Cold")

	def on_submit(self):
		"""Create Journal Entry (JV) upon workflow submission for travel claims"""
		self.update_opportunity_stage()
		if self.activity_type == "Offline Meeting":
			self.create_travel_claim_journal_entry()

	def create_travel_claim_journal_entry(self):
		"""Generate Journal Entry for travel claim (Fuel Expense and/or Bata) using CRM Account Setting"""
		if getattr(self, "journal_entry", None):
			return

		company = self.company or frappe.db.get_single_value("Global Defaults", "default_company")
		if not company:
			company = frappe.db.get_value("Company", {}, "name")

		# Read CRM Account Setting
		crm_setting = None
		fuel_cost_head = None
		bata_cost_head = None
		setting_payable_account = None
		setting_cost_center = None
		if frappe.db.exists("DocType", "CRM Account Setting"):
			crm_setting = frappe.get_single("CRM Account Setting")
			fuel_cost_head = getattr(crm_setting, "fuel_expense_cost_head", None)
			bata_cost_head = getattr(crm_setting, "bata_cost_head", None)
			setting_payable_account = getattr(crm_setting, "default_payable_account", None)
			setting_cost_center = getattr(crm_setting, "default_cost_center", None)

		# Resolve KM Rate from CRM Account Setting if not already on doc
		rate = flt(self.km_charge)
		if rate <= 0 and crm_setting:
			if getattr(crm_setting, "travel_type_rates", None):
				for r in crm_setting.travel_type_rates:
					if r.travel_type == self.travel_type and flt(r.amount) > 0:
						rate = flt(r.amount)
						break
			if rate <= 0 and getattr(crm_setting, "travel_type", None) == self.travel_type and flt(crm_setting.amount) > 0:
				rate = flt(crm_setting.amount)

		if rate <= 0:
			rate = 5.0 if self.travel_type == "BIKE" else 10.0

		fuel_claim = round(flt(self.total_distance) * rate, 2) if flt(self.total_distance) > 0 else 0.0
		bata_claim = round(flt(self.bata), 2) if flt(self.bata) > 0 else 0.0
		total_claim = round(fuel_claim + bata_claim, 2)

		if total_claim <= 0:
			return

		# Cost center resolution
		cost_center = setting_cost_center
		if not cost_center and self.employee:
			cost_center = frappe.db.get_value("Employee", self.employee, "cost_center")
		if not cost_center:
			cost_center = frappe.db.get_value("Company", company, "cost_center")

		# Payable account resolution
		payable_account = setting_payable_account or frappe.db.get_value("Company", company, "default_payable_account")
		if not payable_account:
			payable_account = frappe.db.get_value("Account", {"company": company, "account_type": "Payable", "is_group": 0}, "name")

		# Resolve Fuel Expense Account
		fuel_expense_account = None
		if fuel_cost_head:
			fuel_expense_account = frappe.db.get_value("Accounts", {"parent": fuel_cost_head, "company": company}, "default_account")
		if not fuel_expense_account:
			fuel_expense_account = frappe.db.get_value("Company", company, "default_expense_account")
		if not fuel_expense_account:
			fuel_expense_account = frappe.db.get_value("Account", {"company": company, "account_type": "Expense Account", "is_group": 0}, "name")

		# Resolve Bata Expense Account
		bata_expense_account = None
		if bata_cost_head:
			bata_expense_account = frappe.db.get_value("Accounts", {"parent": bata_cost_head, "company": company}, "default_account")
		if not bata_expense_account:
			bata_expense_account = frappe.db.get_value("Company", company, "default_expense_account")
		if not bata_expense_account:
			bata_expense_account = frappe.db.get_value("Account", {"company": company, "account_type": "Expense Account", "is_group": 0}, "name")

		if not payable_account:
			frappe.msgprint(_("Could not create Journal Entry: Payable account not configured for Company {0}.").format(company))
			return

		je = frappe.new_doc("Journal Entry")
		je.voucher_type = "Journal Entry"
		je.posting_date = nowdate()
		je.company = company
		remark_parts = []
		if fuel_claim > 0:
			remark_parts.append(f"Fuel: ₹{fuel_claim}")
		if bata_claim > 0:
			remark_parts.append(f"Bata: ₹{bata_claim}")
		je.user_remark = f"Travel Claim ({', '.join(remark_parts)}) for Sales Meeting {self.name} - Executive: {self.executive} (Employee: {self.employee})"

		has_cost_head_col = frappe.db.has_column("Journal Entry Account", "cost_head")

		# Debit line 1: Fuel Expense
		if fuel_claim > 0 and fuel_expense_account:
			fuel_entry = {
				"account": fuel_expense_account,
				"debit_in_account_currency": fuel_claim,
				"credit_in_account_currency": 0,
				"user_remark": f"Fuel Expense ({self.total_distance} KM @ ₹{rate}/km)"
			}
			if fuel_cost_head and has_cost_head_col:
				fuel_entry["cost_head"] = fuel_cost_head
			if cost_center:
				fuel_entry["cost_center"] = cost_center
			je.append("accounts", fuel_entry)

		# Debit line 2: Bata Expense
		if bata_claim > 0 and bata_expense_account:
			bata_entry = {
				"account": bata_expense_account,
				"debit_in_account_currency": bata_claim,
				"credit_in_account_currency": 0,
				"user_remark": "Bata Allowance"
			}
			if bata_cost_head and has_cost_head_col:
				bata_entry["cost_head"] = bata_cost_head
			if cost_center:
				bata_entry["cost_center"] = cost_center
			je.append("accounts", bata_entry)

		# Credit line: Employee Payable
		account_dict = {
			"account": payable_account,
			"debit_in_account_currency": 0,
			"credit_in_account_currency": total_claim
		}
		if cost_center:
			account_dict["cost_center"] = cost_center
		if self.employee:
			account_dict["party_type"] = "Employee"
			account_dict["party"] = self.employee

		je.append("accounts", account_dict)
		je.insert(ignore_permissions=True)
		je.submit()

		self.db_set("journal_entry", je.name)
		frappe.msgprint(_("Journal Entry {0} created for Travel Claim ₹{1}").format(je.name, total_claim))
