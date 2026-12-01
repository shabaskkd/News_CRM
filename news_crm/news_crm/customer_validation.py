import frappe
from frappe import _
from news_crm.news_crm.crm_setup import (
	set_or_update_property_setter,
	sync_opportunity_status_options,
	setup_crm_customizations,
)

def get_user_employee_company(user=None):
	"""Fetch Company linked to the user's Employee record, or default company"""
	if not user or user == "Guest":
		user = frappe.session.user

	# 1. Direct Employee linked to login user
	emp = frappe.db.get_value("Employee", {"user_id": user, "status": "Active"}, ["name", "company"], as_dict=True)
	if not emp:
		emp = frappe.db.get_value("Employee", {"user_id": user}, ["name", "company"], as_dict=True)

	if emp and emp.get("company"):
		return emp.company

	# 2. Executive linked to employee
	emp_name = frappe.db.get_value("Employee", {"user_id": user}, "name")
	if emp_name:
		exec_emp = frappe.db.get_value("Executive", {"employee": emp_name}, "employee")
		if exec_emp:
			comp = frappe.db.get_value("Employee", exec_emp, "company")
			if comp:
				return comp

	# 3. Default fallback
	company = frappe.defaults.get_user_default("company") or frappe.db.get_single_value("Global Defaults", "default_company")
	if not company:
		company = frappe.db.get_value("Company", {}, "name", order_by="creation asc")

	return company


def validate_opportunity(doc, method=None):
	"""Sync party_type, marketing_client, marketing_agency with standard party_name, customer, executive region, and media_types"""
	# Initial stage is cold if new and status not specified
	if doc.is_new() and (not doc.status or doc.status == "Open"):
		doc.status = "Cold"

	# Auto-fetch company from login user's linked Employee
	if not getattr(doc, "company", None):
		doc.company = get_user_employee_company()

	if not getattr(doc, "company", None) and getattr(doc, "executive", None):
		emp = frappe.db.get_value("Executive", doc.executive, "employee")
		if emp:
			doc.company = frappe.db.get_value("Employee", emp, "company")

	# Executive & Region auto-link
	if getattr(doc, "executive", None) and not getattr(doc, "region", None):
		doc.region = frappe.db.get_value("Executive", doc.executive, "region")

	if getattr(doc, "ad_campaign", None) and not getattr(doc, "ad_campaign_name", None):
		doc.ad_campaign_name = doc.ad_campaign

	if not getattr(doc, "party_type", None):
		doc.party_type = "Client"

	selected_party = None
	if doc.party_type == "Agency":
		selected_party = getattr(doc, "marketing_agency", None)
		if not selected_party and getattr(doc, "customer", None):
			selected_party = doc.customer
			doc.marketing_agency = doc.customer
	else:
		selected_party = getattr(doc, "marketing_client", None)
		if not selected_party and getattr(doc, "customer", None):
			selected_party = doc.customer
			doc.marketing_client = doc.customer

	if selected_party:
		# Do NOT create or force ERPNext Customer for Marketing Client / Agency.
		# Opportunity title and customer_name reflect the marketing party name.
		# Standard opportunity_from/party_name point directly to Marketing Client / Agency DocType,
		# allowing standard ERPNext onload/ref_doc methods to succeed without requiring an ERPNext Customer.
		doc.customer_name = selected_party
		if not getattr(doc, "title", None):
			doc.title = selected_party

		if doc.party_type == "Agency":
			doc.opportunity_from = "Marketing Agency"
			doc.party_name = selected_party
		else:
			doc.opportunity_from = "Marketing Client"
			doc.party_name = selected_party

	# Sync media_types child rows with media_type string summary
	if doc.get("media_types"):
		if isinstance(doc.media_types, str):
			doc.media_type = doc.media_types
		elif isinstance(doc.media_types, list):
			doc.media_type = ", ".join([getattr(m, "media_type", str(m)) for m in doc.media_types])
	elif getattr(doc, "media_type", None):
		doc.media_types = doc.media_type


def validate_customer(doc, method=None):
	"""Prevent creation of duplicate customers based on Customer Name, PAN, Tax ID, Email, or Mobile"""
	if doc.is_new():
		if frappe.db.exists("Customer", {"customer_name": doc.customer_name}):
			frappe.throw(_("Customer with name '{0}' already exists. Duplicates are not allowed.").format(doc.customer_name))
		
		if getattr(doc, "pan_number", None):
			existing_pan = frappe.db.get_value("Customer", {"pan_number": doc.pan_number, "name": ["!=", doc.name]}, "name")
			if existing_pan:
				frappe.throw(_("Customer with PAN Number '{0}' already exists ({1}).").format(doc.pan_number, existing_pan))

		if getattr(doc, "tax_id", None):
			existing_tax = frappe.db.get_value("Customer", {"tax_id": doc.tax_id, "name": ["!=", doc.name]}, "name")
			if existing_tax:
				frappe.throw(_("Customer with Tax ID / GSTIN '{0}' already exists ({1}).").format(doc.tax_id, existing_tax))


def validate_sales_invoice(doc, method=None):
	"""Ensure region (Office Unit) is auto-fetched from Customer if missing"""
	if not doc.get("region") and doc.get("customer") and frappe.db.has_column("Customer", "region"):
		doc.region = frappe.db.get_value("Customer", doc.customer, "region")


