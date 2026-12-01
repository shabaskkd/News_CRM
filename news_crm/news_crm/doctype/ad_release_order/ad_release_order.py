import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, cint

class AdReleaseOrder(Document):
	@property
	def media_type(self):
		return ", ".join(sorted(list(set(i.platform for i in self.get("items", []) if i.platform))))

	@property
	def primary_executive(self):
		if self.get("executives") and len(self.executives):
			return self.executives[0].executive
		return ""

	def before_insert(self):
		self.sync_party_and_details()
		self.sync_items_and_executives_from_proposal()
		self.calculate_totals()

	def validate(self):
		self.sync_party_and_details()
		if not self.items and self.proposal_reference:
			self.sync_items_and_executives_from_proposal()
		self.calculate_totals()
		self.update_opportunity_stage()

	def sync_party_and_details(self):
		if self.proposal_reference:
			prop = frappe.db.get_value("Ad Proposal", self.proposal_reference, [
				"opportunity", "party_type", "client", "agency", "customer", 
				"executive", "final_amount", "company"
			], as_dict=True)
			if prop:
				if not self.company and prop.get("company"):
					self.company = prop.company
				if not self.opportunity and prop.opportunity:
					self.opportunity = prop.opportunity
				if not self.party_type and prop.party_type:
					self.party_type = prop.party_type
				if not self.client and prop.client:
					self.client = prop.client
				if not self.agency and prop.agency:
					self.agency = prop.agency
				if not self.customer and prop.customer:
					self.customer = prop.customer
				if not self.get("executives") and prop.executive:
					ou = frappe.db.get_value("Executive", prop.executive, "office_unit")
					self.append("executives", {"executive": prop.executive, "office_unit": ou, "percentage": 100.0})

		elif self.opportunity:
			opp = frappe.db.get_value("Opportunity", self.opportunity, [
				"party_type", "marketing_client", "marketing_agency", "customer", 
				"party_name", "executive", "company"
			], as_dict=True)
			if opp:
				if not self.company and opp.get("company"):
					self.company = opp.company
				if not self.party_type and opp.get("party_type"):
					self.party_type = opp.party_type
				if not self.client and opp.get("marketing_client"):
					self.client = opp.marketing_client
				if not self.agency and opp.get("marketing_agency"):
					self.agency = opp.marketing_agency
				if not self.customer:
					self.customer = opp.get("customer") or opp.get("party_name")
				if not self.get("executives") and opp.get("executive"):
					ou = frappe.db.get_value("Executive", opp.executive, "office_unit")
					self.append("executives", {"executive": opp.executive, "office_unit": ou, "percentage": 100.0})

		# Link customer based on bill_to / agency / client
		target_party = self.agency if (self.bill_to == "Agency" or (self.party_type == "Agency" and not self.client)) else self.client
		if target_party and not self.customer:
			# Check direct Customer match by name
			cust = frappe.db.get_value("Customer", target_party, "name")
			if not cust:
				# Check Customer by customer_name
				cust = frappe.db.get_value("Customer", {"customer_name": target_party}, "name")
			if cust:
				self.customer = cust
			else:
				self.customer = target_party

		# Auto-fetch GST Category from Customer
		if self.customer and not self.gst_category:
			cust_gst = frappe.db.get_value("Customer", self.customer, "gst_category")
			if cust_gst:
				self.gst_category = cust_gst

	def sync_items_and_executives_from_proposal(self):
		if not self.proposal_reference:
			return

		try:
			prop = frappe.get_doc("Ad Proposal", self.proposal_reference)
		except Exception:
			return

		if not self.items:
			platform_totals = {}

			# 1. TV Items -> Time Sales
			tv_sum = sum(flt(it.amount or (flt(it.quantity or 1) * flt(it.net_rate or it.standard_rate or 0))) for it in (prop.get("tv_items") or []))
			if tv_sum > 0:
				platform_totals["Time Sales"] = platform_totals.get("Time Sales", 0.0) + tv_sum

			# 2. Digital Items
			for it in (prop.get("digital_items") or []):
				pl = it.platform or "Digital Sales"
				amt = flt(it.amount or (flt(it.quantity or 1) * flt(it.net_rate or it.standard_rate or 0)))
				platform_totals[pl] = platform_totals.get(pl, 0.0) + amt

			# 3. Event Items
			event_sum = sum(flt(it.amount or (flt(it.quantity or 1) * flt(it.net_rate or it.standard_rate or 0))) for it in (prop.get("event_items") or []))
			if event_sum > 0:
				platform_totals["Event"] = platform_totals.get("Event", 0.0) + event_sum

			# 4. Standard Line Items
			for it in (prop.get("items") or []):
				pl = "Digital Sales"
				amt = flt(it.amount or (flt(it.quantity or 1) * flt(it.net_rate or it.standard_rate or 0)))
				platform_totals[pl] = platform_totals.get(pl, 0.0) + amt

			for pl, amt in platform_totals.items():
				self.append("items", {
					"platform": pl,
					"amount": round(amt, 2),
					"description": f"Imported from Proposal {prop.name}"
				})

		if not self.get("executives") and prop.executive:
			ou = frappe.db.get_value("Executive", prop.executive, "office_unit")
			self.append("executives", {
				"executive": prop.executive,
				"office_unit": ou,
				"percentage": 100.0
			})

	def calculate_totals(self):
		net_total = 0.0
		for it in (self.get("items") or []):
			amt = flt(it.amount) or 0.0
			it.amount = round(amt, 2)
			net_total += it.amount

		self.net_total = round(net_total, 2)

		total_tax = 0.0
		for tx in (self.get("taxes") or []):
			rate = flt(tx.rate) or 0.0
			charge_type = tx.charge_type or "On Net Total"

			if charge_type == "On Net Total":
				tx.tax_amount = round(self.net_total * (rate / 100.0), 2)
			elif charge_type == "Actual":
				tx.tax_amount = round(rate, 2)
			else:
				tx.tax_amount = round(self.net_total * (rate / 100.0), 2)

			tx.total = round(self.net_total + tx.tax_amount, 2)
			total_tax += flt(tx.tax_amount)

		self.total_taxes_and_charges = round(total_tax, 2)
		self.grand_total = round(self.net_total + self.total_taxes_and_charges, 2)

		if self.items:
			self.total_ro_amount = self.grand_total
		elif not self.grand_total and self.total_ro_amount:
			self.grand_total = self.total_ro_amount
			self.net_total = self.total_ro_amount

		# Calculate executive allocated amounts and office units
		base_amount = self.grand_total or self.net_total or self.total_ro_amount or 0.0
		exec_rows = self.get("executives") or []
		missing_ou_execs = list({ex.executive for ex in exec_rows if not ex.office_unit and ex.executive})
		ou_map = {}
		if missing_ou_execs:
			ou_map = dict(
				frappe.get_all("Executive", filters={"name": ["in", missing_ou_execs]}, fields=["name", "office_unit"], as_list=True)
			)
		for ex in exec_rows:
			if not ex.office_unit and ex.executive:
				ex.office_unit = ou_map.get(ex.executive)
			pct = flt(ex.percentage) if ex.percentage is not None else 100.0
			ex.allocated_amount = round(base_amount * (pct / 100.0), 2)

	def after_insert(self):
		self.update_opportunity_stage()

	def on_update(self):
		self.update_opportunity_stage()

	def on_submit(self):
		if self.ro_status in ["Draft", "Pending Verification"]:
			self.ro_status = "Approved"
			self.db_set("ro_status", "Approved")
		self.update_opportunity_stage()

	def update_opportunity_stage(self):
		if self.opportunity:
			frappe.db.set_value("Opportunity", self.opportunity, "status", "RO Received")


@frappe.whitelist()
def get_tax_template_details(taxes_and_charges):
	if not taxes_and_charges:
		return []
	doc = frappe.get_doc("Sales Taxes and Charges Template", taxes_and_charges)
	doc.check_permission("read")
	taxes = []
	for row in doc.taxes:
		rate = flt(row.rate)
		if not rate:
			head = (row.account_head or "").upper()
			if "CGST" in head or "SGST" in head:
				rate = 9.0
			elif "IGST" in head:
				rate = 18.0

		taxes.append({
			"charge_type": row.charge_type or "On Net Total",
			"row_id": row.row_id,
			"account_head": row.account_head,
			"description": row.description,
			"rate": rate,
			"cost_center": row.cost_center or doc.company
		})
	return taxes


@frappe.whitelist()
def get_executive_details(executive):
	frappe.has_permission("Executive", "read", throw=True)
	if not executive:
		return {}
	ou = frappe.db.get_value("Executive", executive, ["office_unit", "branch", "region"], as_dict=True)
	return ou or {}
