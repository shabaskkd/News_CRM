# Copyright (c) 2026, Shabas Ahammed (shabaseravannur3@gmail.com) and contributors
# For license information, please see license.txt

import math
import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, flt, get_datetime, getdate, nowdate

def is_company_eligible_for_travel_claim(company):
	"""Check if the company is configured and enabled for Travel & Bata Claims in CRM Account Setting"""
	if not company or not frappe.db.exists("DocType", "CRM Account Setting"):
		return False
	crm_setting = frappe.get_single("CRM Account Setting")
	ledgers = getattr(crm_setting, "employee_expense_ledgers", None) or getattr(crm_setting, "employee_ledgers", None) or []
	for row in ledgers:
		if row.company == company:
			val = getattr(row, "enable_travel_claim", 1)
			return bool(val if val is not None else 1)
	return False

def is_doc_eligible_for_travel_claim(doc_or_employee, company=None):
	"""
	Check if employee and company are eligible for Travel & Bata Claims:
	- If employee is specified, employee's linked company must be configured and enabled.
	- If company is specified, company must be configured and enabled.
	- If either is not eligible, returns False.
	"""
	if hasattr(doc_or_employee, "get"):
		employee = doc_or_employee.get("employee")
		company = doc_or_employee.get("company") or company
	elif isinstance(doc_or_employee, str):
		employee = doc_or_employee
	else:
		employee = getattr(doc_or_employee, "employee", None)
		company = getattr(doc_or_employee, "company", company)

	emp_company = None
	if employee:
		emp_company = frappe.db.get_value("Employee", employee, "company")
		if emp_company and not is_company_eligible_for_travel_claim(emp_company):
			return False

	if company and not is_company_eligible_for_travel_claim(company):
		return False

	if not emp_company and not company:
		return False

	return True

class SalesMeetingRegister(Document):
	def before_insert(self):
		self.sync_party_details()
		self.set_employee_from_executive()

	def validate(self):
		self.sync_party_details()
		self.set_employee_from_executive()
		self.calculate_trip_metrics()
		self.update_opportunity_stage()

	def on_update(self):
		self.update_opportunity_stage()

	def sync_party_details(self):
		"""Sync client/agency from Opportunity if missing"""
		if self.opportunity:
			opp = frappe.db.get_value("Opportunity", self.opportunity, ["party_type", "marketing_client", "marketing_agency", "executive"], as_dict=True)
			if opp:
				if not self.party_type and opp.get("party_type"):
					self.party_type = opp.party_type
				if not self.client and opp.get("marketing_client"):
					self.client = opp.marketing_client
				if not self.agency and opp.get("marketing_agency"):
					self.agency = opp.marketing_agency
				if not self.executive and opp.get("executive"):
					self.executive = opp.executive

			if not self.get("platform"):
				opp_doc = frappe.get_doc("Opportunity", self.opportunity)
				for p in (opp_doc.get("platform") or []):
					self.append("platform", {"platform": p.platform})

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
		"""Calculate Total Distance, Total Hours, K.M Charge, and Bata from Batta Policy"""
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

		# Verify if employee's company is eligible for Travel & Bata Claims
		if not is_doc_eligible_for_travel_claim(self):
			self.km_charge = 0.0
			self.bata = 0.0
			return

		# 3. K.M Charge rate determination from CRM Account Setting
		if not flt(self.km_charge):
			rate = None
			if frappe.db.exists("DocType", "CRM Account Setting"):
				crm_setting = frappe.get_single("CRM Account Setting")
				if getattr(crm_setting, "travel_type_rates", None):
					for r in crm_setting.travel_type_rates:
						if r.travel_type == self.travel_type and flt(r.amount) > 0:
							rate = flt(r.amount)
							break
				if rate is None and getattr(crm_setting, "travel_type", None) == self.travel_type and flt(crm_setting.amount) > 0:
					rate = flt(crm_setting.amount)
			if not rate:
				rate = 5.0 if (self.travel_type or "").upper() == "BIKE" else 10.0
			self.km_charge = rate

		# 4. Auto-calculate Bata if not manually provided or if 0
		if self.activity_type == "Offline Meeting" and not flt(self.bata):
			bata_res = calculate_sales_meeting_batta(
				executive=self.executive,
				starting_date_and_time=self.starting_date_and_time,
				ending_date_and_time=self.ending_date_and_time,
				total_distance=self.total_distance,
				total_hours=self.total_hours
			)
			if bata_res and bata_res.get("bata") is not None:
				self.bata = flt(bata_res.get("bata"))

	def update_opportunity_stage(self):
		if not self.opportunity or not frappe.db.exists("Opportunity", self.opportunity):
			return

		update_fields = {}

		# 1. Update status based on meeting outcome
		if self.outcome:
			target_status = self.outcome
			opp_meta = frappe.get_meta("Opportunity")
			status_field = opp_meta.get_field("status")
			status_options = [opt.strip() for opt in (status_field.options or "").split("\n") if opt.strip()]
			if self.outcome in status_options:
				target_status = self.outcome
			elif frappe.db.exists("Ad Activity Outcome Master", self.outcome):
				st = frappe.db.get_value("Ad Activity Outcome Master", self.outcome, "default_stage")
				if st:
					target_status = st
			update_fields["status"] = target_status
		else:
			if getattr(self, "name", None):
				latest_in_db = frappe.db.sql("""
					SELECT outcome
					FROM `tabSales Meeting Register`
					WHERE opportunity = %s AND name != %s AND docstatus < 2 AND outcome IS NOT NULL AND outcome != ""
					ORDER BY creation DESC
					LIMIT 1
				""", (self.opportunity, self.name), as_dict=True)
			else:
				latest_in_db = frappe.db.sql("""
					SELECT outcome
					FROM `tabSales Meeting Register`
					WHERE opportunity = %s AND docstatus < 2 AND outcome IS NOT NULL AND outcome != ""
					ORDER BY creation DESC
					LIMIT 1
				""", (self.opportunity,), as_dict=True)
			if latest_in_db and latest_in_db[0].outcome:
				st = frappe.db.get_value("Ad Activity Outcome Master", latest_in_db[0].outcome, "default_stage") or latest_in_db[0].outcome
				update_fields["status"] = st

		# 2. Update next_follow_up_date if provided
		if getattr(self, "next_follow_up_date", None):
			update_fields["next_follow_up_date"] = self.next_follow_up_date
			if frappe.db.has_column("Opportunity", "expected_closing"):
				update_fields["expected_closing"] = self.next_follow_up_date

		if update_fields:
			valid_updates = {f: v for f, v in update_fields.items() if frappe.db.has_column("Opportunity", f)}
			if valid_updates:
				frappe.db.set_value("Opportunity", self.opportunity, valid_updates, update_modified=True)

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
		if not self.opportunity or not frappe.db.exists("Opportunity", self.opportunity):
			return
		latest_meeting = frappe.db.sql("""
			SELECT name, outcome, next_follow_up_date, creation
			FROM `tabSales Meeting Register`
			WHERE opportunity = %s AND name != %s AND docstatus < 2
			ORDER BY creation DESC
			LIMIT 1
		""", (self.opportunity, self.name or ""), as_dict=True)

		update_fields = {}
		if latest_meeting:
			target_outcome = latest_meeting[0].outcome
			if target_outcome:
				st = frappe.db.get_value("Ad Activity Outcome Master", target_outcome, "default_stage") or target_outcome
				update_fields["status"] = st
			else:
				update_fields["status"] = "Cold"

			if latest_meeting[0].next_follow_up_date:
				update_fields["next_follow_up_date"] = latest_meeting[0].next_follow_up_date
				if frappe.db.has_column("Opportunity", "expected_closing"):
					update_fields["expected_closing"] = latest_meeting[0].next_follow_up_date
			else:
				update_fields["next_follow_up_date"] = None
		else:
			update_fields["status"] = "Cold"
			update_fields["next_follow_up_date"] = None

		valid_updates = {f: v for f, v in update_fields.items() if frappe.db.has_column("Opportunity", f)}
		if valid_updates:
			frappe.db.set_value("Opportunity", self.opportunity, valid_updates, update_modified=True)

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

		if not is_doc_eligible_for_travel_claim(self, company):
			return

		# Read CRM Account Setting
		crm_setting = None
		fuel_cost_head = None
		bata_cost_head = None
		if frappe.db.exists("DocType", "CRM Account Setting"):
			crm_setting = frappe.get_single("CRM Account Setting")
			fuel_cost_head = getattr(crm_setting, "fuel_expense_cost_head", None)
			bata_cost_head = getattr(crm_setting, "bata_cost_head", None)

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
			rate = 5.0 if (self.travel_type or "").upper() == "BIKE" else 10.0

		fuel_claim = round(flt(self.total_distance) * rate, 2) if flt(self.total_distance) > 0 else 0.0
		bata_claim = round(flt(self.bata), 2) if flt(self.bata) > 0 else 0.0
		total_claim = round(fuel_claim + bata_claim, 2)

		if total_claim <= 0:
			return

		# Cost center resolution: Employee cost center -> Company cost center
		cost_center = None
		if self.employee:
			cost_center = frappe.db.get_value("Employee", self.employee, "cost_center")
		if not cost_center:
			cost_center = frappe.db.get_value("Company", company, "cost_center")

		# Payable account resolution:
		# 1. Check CRM Account Setting company employee expense ledger child table
		payable_account = None
		if crm_setting:
			employee_ledgers = getattr(crm_setting, "employee_expense_ledgers", None) or getattr(crm_setting, "employee_ledgers", None)
			if employee_ledgers:
				for row in employee_ledgers:
					if row.company == company and row.payable_account:
						payable_account = row.payable_account
						break

		# 2. If not in child table, check if Staff Payable account exists for the company
		if not payable_account:
			staff_acc = frappe.db.sql("""
				SELECT name FROM `tabAccount`
				WHERE company = %s
				  AND is_group = 0
				  AND (
				      name LIKE 'Staff Payable%%'
				      OR name LIKE 'Staff Payables%%'
				      OR name LIKE 'Employee Payable%%'
				      OR name LIKE 'Expense Claim Payable%%'
				      OR account_name IN ('Staff Payable', 'Staff Payables', 'Employee Payable')
				  )
				ORDER BY
				  CASE
				      WHEN name LIKE 'Staff Payable - %%' THEN 1
				      WHEN name LIKE 'Staff Payable%%' THEN 2
				      ELSE 3
				  END
				LIMIT 1
			""", (company,), as_dict=True)
			if staff_acc:
				payable_account = staff_acc[0].name

		# 3. Fallback to Company default payable account
		if not payable_account:
			payable_account = frappe.db.get_value("Company", company, "default_payable_account")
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


@frappe.whitelist()
def calculate_sales_meeting_batta(executive=None, starting_date_and_time=None, ending_date_and_time=None, total_distance=0, total_hours=0, company=None):
	frappe.has_permission("Sales Meeting Register", "read", throw=True)
	"""
	Calculates Bata for Sales Meeting Register:
	- Condition: Always Inside Kerala
	- Based on Executive's linked Employee designation -> Batta Policy
	- Matches Trip Sheet / Batta Claim logic:
	  * Total Hours: calculated from start and end datetime
	  * Number of days: max(1, ceil(total_hours / 24))
	  * Overnight stay (end date > start date):
	    bata = number_of_days * inside_kerala__ (Daily Batta with Overnight Stay)
	  * Without overnight stay:
	    1) If total_distance >= 100 km and total_hours >= 8:
	       bata = number_of_days * inside_kerala (Daily Batta without Overnight Stay)
	    2) Else if (50 <= total_distance < 100 and total_hours >= 6) or (total_distance >= 100 and 6 <= total_hours < 8):
	       Food allowance based on meal timing windows between starting_date_and_time and ending_date_and_time:
	       - Breakfast window (04:00 - 09:00): break_fast
	       - Lunch window (12:30 - 14:00): lunch
	       - Dinner window (18:00 - 21:00): dinner
	       bata = sum of eligible meals.
	       If food allowance == 0 but inside_kerala > 0, fallback to inside_kerala.
	    3) Else (distance < 50 km or total_hours < 6 hrs):
	       bata = 0
	"""
	total_distance = flt(total_distance or 0)
	total_hours = flt(total_hours or 0)

	start_dt = None
	end_dt = None
	if starting_date_and_time and ending_date_and_time:
		start_dt = get_datetime(starting_date_and_time)
		end_dt = get_datetime(ending_date_and_time)
		if end_dt > start_dt and total_hours <= 0:
			total_hours = round((end_dt - start_dt).total_seconds() / 3600.0, 2)

	# 1. Resolve Employee and Designation
	employee = None
	designation = None
	if executive:
		employee = frappe.db.get_value("Executive", executive, "employee")
	if not employee and frappe.session.user != "Guest":
		employee = frappe.db.get_value("Employee", {"user_id": frappe.session.user}, "name")

	# Check company eligibility for Travel & Bata
	if not is_doc_eligible_for_travel_claim(employee, company):
		return {
			"bata": 0.0,
			"total_hours": total_hours,
			"designation": None,
			"policy": None,
			"reason": "Employee or company is not eligible for Travel and Bata claims"
		}

	if employee:
		designation = frappe.db.get_value("Employee", employee, "designation")


	# 2. Find Batta Policy
	batta_policy_name = None
	if designation:
		batta_policy_name = frappe.db.get_value(
			"Batta Policy Designation",
			{"designation": designation, "parenttype": "Batta Policy"},
			"parent"
		)

	if not batta_policy_name:
		batta_policy_name = frappe.db.get_value("Batta Policy", {}, "name")

	if not batta_policy_name:
		return {
			"bata": 0.0,
			"total_hours": total_hours,
			"designation": designation,
			"policy": None,
			"reason": "No Batta Policy configured"
		}

	policy = frappe.get_doc("Batta Policy", batta_policy_name)
	daily_batta_without_overnight = flt(policy.get("inside_kerala") or 0)
	daily_batta_with_overnight = flt(policy.get("inside_kerala__") or 0)
	break_fast = flt(policy.get("break_fast") or 0)
	lunch = flt(policy.get("lunch") or 0)
	dinner = flt(policy.get("dinner") or 0)

	number_of_days = max(1, math.ceil(total_hours / 24.0)) if total_hours > 0 else 1

	is_overnight = False
	if start_dt and end_dt:
		is_overnight = getdate(end_dt) > getdate(start_dt)

	bata_amount = 0.0
	calc_reason = "No allowance condition met (distance < 50 km or hours < 6 hrs)"

	# Case 1: Overnight Stay
	if is_overnight:
		bata_amount = number_of_days * daily_batta_with_overnight
		calc_reason = f"Overnight stay ({number_of_days} day(s) @ ₹{daily_batta_with_overnight}/day)"

	# Case 2: Full Daily Batta (100+ KM and >= 8 Hours)
	elif total_distance >= 100 and total_hours >= 8:
		bata_amount = number_of_days * daily_batta_without_overnight
		calc_reason = f"Full Daily Batta (Distance {total_distance} km >= 100 km, Hours {total_hours} >= 8 hrs: ₹{daily_batta_without_overnight})"

	# Case 3: Food Allowance (50-100 KM and >= 6 Hours OR 100+ KM and 6-8 Hours)
	elif ((50 <= total_distance < 100 and total_hours >= 6) or (total_distance >= 100 and 6 <= total_hours < 8)):
		food_allowance = 0.0
		if start_dt and end_dt:
			current_date = getdate(start_dt)
			end_date = getdate(end_dt)
			while current_date <= end_date:
				bf_start = get_datetime(f"{current_date} 04:00")
				bf_end = get_datetime(f"{current_date} 09:00")
				lu_start = get_datetime(f"{current_date} 12:30")
				lu_end = get_datetime(f"{current_date} 14:00")
				di_start = get_datetime(f"{current_date} 18:00")
				di_end = get_datetime(f"{current_date} 21:00")

				if (start_dt <= bf_start <= end_dt) or (start_dt <= bf_end <= end_dt) or (bf_start <= start_dt and end_dt <= bf_end):
					food_allowance += break_fast
				if (start_dt <= lu_start <= end_dt) or (start_dt <= lu_end <= end_dt) or (lu_start <= start_dt and end_dt <= lu_end):
					food_allowance += lunch
				if (start_dt <= di_start <= end_dt) or (start_dt <= di_end <= end_dt) or (di_start <= start_dt and end_dt <= di_end):
					food_allowance += dinner

				current_date = add_days(current_date, 1)

		if food_allowance > 0:
			bata_amount = food_allowance
			calc_reason = f"Food Allowance (Distance {total_distance} km, Hours {total_hours} hrs: ₹{food_allowance})"
		elif daily_batta_without_overnight > 0:
			bata_amount = daily_batta_without_overnight
			calc_reason = f"Daily Batta fallback (Distance {total_distance} km, Hours {total_hours} hrs: ₹{daily_batta_without_overnight})"

	return {
		"bata": round(bata_amount, 2),
		"total_hours": total_hours,
		"designation": designation,
		"policy": batta_policy_name,
		"reason": calc_reason
	}
