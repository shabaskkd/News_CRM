import frappe
from frappe import _
from frappe.model.document import Document

class AdProposal(Document):
	def before_insert(self):
		self.set_proposal_version()
		self.sync_party_and_platform()

	def set_proposal_version(self):
		if self.opportunity:
			existing_count = frappe.db.count("Ad Proposal", {
				"opportunity": self.opportunity,
				"name": ["!=", self.name or ""]
			})
			self.proposal_version = f"V{existing_count + 1}"
		elif not self.proposal_version:
			self.proposal_version = "V1"

	def validate(self):
		if not self.proposal_version:
			self.set_proposal_version()
		self.sync_party_and_platform()
		if self.proposal_status in ["Finalized", "Accepted"]:
			self.is_finalized = 1
		if self.is_finalized and not self.is_new():
			# Verify if document is locked
			old_doc = self.get_doc_before_save()
			if old_doc and old_doc.is_finalized and old_doc.proposal_status in ["Finalized", "Accepted"]:
				if self.proposal_status not in ["Revised", "Rejected", "Expired"]:
					frappe.throw(_("Finalized / Accepted Proposal '{0}' is locked. To modify, create a Revised Proposal version or reset state.").format(self.name))

		self.calculate_totals()
		self.evaluate_discount_approval()

	def on_submit(self):
		if self.proposal_status in ["Draft", "Pending Approval", "Approved"]:
			self.proposal_status = "Sent"
			self.db_set("proposal_status", "Sent")
		self.update_opportunity_stage()

	def on_cancel(self):
		self.revert_opportunity_stage()

	def revert_opportunity_stage(self):
		if not self.opportunity:
			return
		other_submitted = frappe.db.get_value("Ad Proposal", {
			"opportunity": self.opportunity,
			"name": ["!=", self.name],
			"docstatus": 1
		}, "name")
		if other_submitted:
			frappe.db.set_value("Opportunity", self.opportunity, "status", "Proposal Sent")
			return

		latest_meeting = frappe.db.sql("""
			SELECT outcome
			FROM `tabSales Meeting Register`
			WHERE opportunity = %s AND docstatus < 2 AND outcome IS NOT NULL AND outcome != ""
			ORDER BY creation DESC
			LIMIT 1
		""", (self.opportunity,), as_dict=True)
		if latest_meeting and latest_meeting[0].outcome:
			opp_meta = frappe.get_meta("Opportunity")
			status_field = opp_meta.get_field("status")
			status_options = [opt.strip() for opt in (status_field.options or "").split("\n") if opt.strip()]
			st = latest_meeting[0].outcome
			if st not in status_options and frappe.db.exists("Ad Activity Outcome Master", st):
				mapped = frappe.db.get_value("Ad Activity Outcome Master", st, "default_stage")
				if mapped:
					st = mapped
			frappe.db.set_value("Opportunity", self.opportunity, "status", st)
		else:
			frappe.db.set_value("Opportunity", self.opportunity, "status", "Cold")

	@property
	def media_type(self):
		return ", ".join([p.platform for p in self.get("platform", [])]) or "Television"

	def sync_party_and_platform(self):
		if self.opportunity:
			opp = frappe.db.get_value("Opportunity", self.opportunity, ["party_type", "marketing_client", "marketing_agency", "customer", "party_name", "executive", "company"], as_dict=True)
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
				if not self.executive and opp.get("executive"):
					self.executive = opp.executive

		if not self.client_logo:
			if self.client:
				self.client_logo = frappe.db.get_value("Marketing Client", self.client, "logo") or frappe.db.get_value("Client", self.client, "logo")
			if not self.client_logo and self.customer:
				self.client_logo = frappe.db.get_value("Customer", self.customer, "image")
			if not self.client_logo and self.agency:
				self.client_logo = frappe.db.get_value("Marketing Agency", self.agency, "logo") or frappe.db.get_value("Agency", self.agency, "logo")

		if not self.get("platform") and self.opportunity:
			opp_doc = frappe.get_doc("Opportunity", self.opportunity)
			for p in (opp_doc.get("platform") or []):
				self.append("platform", {"platform": p.platform})

		# Only assign customer if an actual ERPNext Customer exists
		party = self.client if self.party_type == "Client" else self.agency
		if party and frappe.db.exists("Customer", party):
			self.customer = party
		elif self.customer and not frappe.db.exists("Customer", self.customer):
			self.customer = None

		if not self.tv_required and not self.digital_required and not self.event_required:
			platforms = [str(getattr(p, "platform", p) or "").lower() for p in (self.get("platform") or [])]
			for p in platforms:
				if any(k in p for k in ["tv", "television", "time sales"]):
					self.tv_required = 1
				if any(k in p for k in ["digital", "website", "online"]):
					self.digital_required = 1
				if "event" in p:
					self.event_required = 1

		if self.company:
			comp_currency = frappe.get_cached_value("Company", self.company, "default_currency")
			if comp_currency:
				if not self.currency or (self.is_new() and self.currency == (frappe.db.get_default("currency") or "INR") and comp_currency != self.currency):
					self.currency = comp_currency
			elif not self.currency:
				self.currency = "INR"

	def calculate_totals(self):
		from news_crm.news_crm.doctype.ad_property_standard_rate_master.ad_property_standard_rate_master import get_property_rate

		total_rate = 0.0
		total_discount = 0.0

		def calc_item_gross(item, media_type):
			if not item.standard_rate and item.property:
				item.standard_rate = get_property_rate(
					property_name=item.property,
					media_type=media_type,
					program=item.get("program"),
					start_time=item.get("start_time"),
					end_time=item.get("end_time"),
					event=item.get("event"),
					platform=item.get("platform"),
					digital_category=item.get("digital_category")
				)
			if not item.get("calculation_method") and item.property:
				item.calculation_method = frappe.db.get_value("Ad Property Master", item.property, "calculation_method") or "Quantity"

			method = item.get("calculation_method") or "Quantity"
			qty = float(item.quantity) if item.quantity is not None else 1.0
			days = int(item.number_of_days) if item.number_of_days else 1
			months = int(item.number_of_months) if item.get("number_of_months") else 1
			spots = int(item.number_of_spots) if item.get("number_of_spots") else 1
			seconds = int(item.duration_seconds) if item.get("duration_seconds") else 1
			rate = float(item.standard_rate or 0.0)

			if method == "Seconds":
				gross = qty * days * spots * seconds * rate
			elif method == "Days":
				gross = qty * days * rate
			elif method == "Month":
				gross = qty * months * rate
			elif method == "Quantity":
				gross = qty * rate
			else:
				gross = qty * days * spots * rate

			disc_pct = float(item.discount_percentage or 0.0)
			item_disc = (gross * disc_pct) / 100.0
			item_net_rate = rate - (rate * disc_pct / 100.0)
			item_net_amount = gross - item_disc

			item.discount_amount = item_disc
			item.net_rate = item_net_rate
			item.amount = item_net_amount
			return gross, item_disc

		# 1. Television (TV) Items
		for item in self.get("tv_items") or []:
			g, d = calc_item_gross(item, "Television")
			total_rate += g
			total_discount += d

		# 2. Digital Items
		for item in self.get("digital_items") or []:
			g, d = calc_item_gross(item, "Digital")
			total_rate += g
			total_discount += d

		# 3. Event Items
		for item in self.get("event_items") or []:
			g, d = calc_item_gross(item, "Event")
			total_rate += g
			total_discount += d

		# 4. Legacy Line Items fallback (if any)
		for item in self.get("items") or []:
			g, d = calc_item_gross(item, "Television")
			total_rate += g
			total_discount += d

		has_items = bool(self.get("tv_items") or self.get("digital_items") or self.get("event_items") or self.get("items"))
		if has_items:
			self.total_rate_amount = total_rate
			self.total_discount_amount = total_discount

			if total_rate > 0:
				self.overall_discount_percentage = (total_discount / total_rate) * 100.0
			else:
				self.overall_discount_percentage = 0.0

			tax = self.tax_amount or 0.0
			self.final_amount = (total_rate - total_discount) + tax
		elif not self.final_amount:
			self.final_amount = 0.0

	def evaluate_discount_approval(self):
		"""Evaluates approval hierarchy required based on overall discount percentage"""
		disc_pct = self.overall_discount_percentage or 0.0

		# Fetch matrix limits or standard defaults
		matrix = frappe.db.get_singles_dict("Ad Discount Approval Matrix")
		exec_limit = float(matrix.get("executive_max_discount") or 10.0)
		bu_limit = float(matrix.get("bu_head_max_discount") or 20.0)
		branch_limit = float(matrix.get("branch_head_max_discount") or 30.0)
		region_limit = float(matrix.get("region_head_max_discount") or 40.0)

		if disc_pct <= exec_limit:
			self.approval_level_required = "None"
		elif disc_pct <= bu_limit:
			self.approval_level_required = "BU Head"
		elif disc_pct <= branch_limit:
			self.approval_level_required = "Branch Head"
		elif disc_pct <= region_limit:
			self.approval_level_required = "Region Head"
		else:
			self.approval_level_required = "CEO"

		if self.approval_level_required != "None" and self.proposal_status == "Draft":
			self.proposal_status = "Pending Approval"

	def update_opportunity_stage(self):
		if self.opportunity:
			frappe.db.set_value("Opportunity", self.opportunity, "status", "Proposal Sent")
			if self.proposal_status in ["Finalized", "Accepted"]:
				self.is_finalized = 1

@frappe.whitelist()
def get_next_proposal_version(opportunity):
	frappe.has_permission("Ad Proposal", "read", throw=True)
	if not opportunity:
		return "V1"
	existing_count = frappe.db.count("Ad Proposal", {"opportunity": opportunity})
	return f"V{existing_count + 1}"
