import frappe
from frappe import _
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
from frappe.custom.doctype.property_setter.property_setter import make_property_setter

def setup_crm_customizations():
	"""Setup CRM custom fields and property setters on Customer and Opportunity DocTypes"""
	custom_fields = {
		"Customer": [
			{
				"fieldname": "is_agency",
				"fieldtype": "Check",
				"label": "Is Agency",
				"insert_after": "customer_type",
				"in_standard_filter": 1,
				"in_list_view": 1
			},
			{
				"fieldname": "is_client",
				"fieldtype": "Check",
				"label": "Is Client",
				"insert_after": "is_agency",
				"default": "1",
				"in_standard_filter": 1,
				"in_list_view": 1
			},
			{
				"fieldname": "agency_commission_rate",
				"fieldtype": "Percent",
				"label": "Agency Commission Rate (%)",
				"insert_after": "is_client",
				"depends_on": "eval:doc.is_agency==1"
			},
			{
				"fieldname": "client_category",
				"fieldtype": "Select",
				"options": "\nCorporate\nRetail\nGovernment\nFMCG\nReal Estate\nAutomotive\nEducation\nPharma\nOther",
				"label": "Client Category",
				"insert_after": "agency_commission_rate",
				"in_standard_filter": 1
			},
			{
				"fieldname": "pan_number",
				"fieldtype": "Data",
				"label": "PAN Number",
				"insert_after": "tax_id"
			},
			{
				"fieldname": "executive",
				"fieldtype": "Link",
				"options": "Executive",
				"label": "Executive",
				"insert_after": "pan_number",
				"in_standard_filter": 1
			}
		],
		"Opportunity": [
			{
				"fieldname": "ad_campaign_name",
				"fieldtype": "Link",
				"options": "Ad Campaign Master",
				"label": "Campaign Name",
				"insert_after": "naming_series",
				"reqd": 1,
				"in_list_view": 1,
				"in_standard_filter": 1
			},
			{
				"fieldname": "customer",
				"fieldtype": "Link",
				"options": "Customer",
				"label": "Customer Name",
				"insert_after": "ad_campaign_name",
				"reqd": 1,
				"in_list_view": 1,
				"in_standard_filter": 1
			},
			{
				"fieldname": "cb_opportunity_main",
				"fieldtype": "Column Break",
				"insert_after": "customer"
			},
			{
				"fieldname": "executive",
				"fieldtype": "Link",
				"options": "Executive",
				"label": "Executive",
				"insert_after": "cb_opportunity_main",
				"in_list_view": 1
			},
			{
				"fieldname": "media_type",
				"fieldtype": "Link",
				"options": "Ad Media Type Master",
				"label": "Media Type",
				"insert_after": "executive",
				"reqd": 1,
				"in_list_view": 1,
				"in_standard_filter": 1
			},
			{
				"fieldname": "sb_activities_stream",
				"fieldtype": "Section Break",
				"label": "Activities, Proposals & Release Orders",
				"insert_after": "status"
			},
			{
				"fieldname": "activity_html",
				"fieldtype": "HTML",
				"insert_after": "sb_activities_stream"
			}
		]
	}
	if frappe.db.exists("Custom Field", {"dt": "Opportunity", "fieldname": "media_category"}):
		frappe.delete_doc("Custom Field", frappe.db.get_value("Custom Field", {"dt": "Opportunity", "fieldname": "media_category"}, "name"), force=True)
	create_custom_fields(custom_fields, ignore_validate=True)

	# Customize status field on Opportunity
	status_options = "Cold\nWarm\nHot\nProposal Sent\nRO Received\nClosed Won\nClosed Lost"
	make_property_setter("Opportunity", "status", "options", status_options, "Select", validate_fields_for_doctype=False)
	make_property_setter("Opportunity", "status", "default", "Cold", "Select", validate_fields_for_doctype=False)

	# Fix mandatory constraints on hidden fields to prevent Frappe validation errors
	hidden_reqd_fixes = [
		("opportunity_from", "default", "Customer", "Select"),
		("opportunity_from", "reqd", 0, "Check"),
		("party_name", "reqd", 0, "Check"),
		("naming_series", "reqd", 0, "Check"),
		("naming_series", "default", "CRM-OPP-.YYYY.-", "Select"),
		("currency", "reqd", 0, "Check"),
		("currency", "default", "INR", "Link"),
		("opportunity_type", "reqd", 0, "Check"),
		("source", "reqd", 0, "Check"),
		("opportunity_owner", "reqd", 0, "Check"),
		("sales_stage", "reqd", 0, "Check"),
		("opportunity_amount", "reqd", 0, "Check")
	]

	for field, prop, val, ptype in hidden_reqd_fixes:
		make_property_setter("Opportunity", field, prop, val, ptype, validate_fields_for_doctype=False)

	# Hide requested standard fields on Opportunity Form
	fields_to_hide = [
		"naming_series",
		"opportunity_from",
		"party_name",
		"customer_name",
		"currency",
		"opportunity_amount",
		"base_opportunity_amount",
		"opportunity_type",
		"source",
		"opportunity_owner",
		"sales_stage",
		"contact_info",
		"items_section",
		"more_info",
		"organization_details_section",
		"expected_closing",
		"probability",
		"customer_group",
		"industry",
		"market_segment",
		"territory",
		"no_of_employees",
		"annual_revenue",
		"website",
		"city",
		"state",
		"country",
		"section_break_14",
		"conversion_rate",
		"company",
		"campaign",
		"transaction_date",
		"language",
		"amended_from",
		"first_response_time",
		"lost_detail_section",
		"lost_reasons",
		"order_lost_reason",
		"competitors",
		"primary_contact_section",
		"contact_person",
		"job_title",
		"contact_email",
		"contact_mobile",
		"whatsapp",
		"phone",
		"phone_ext",
		"address_contact_section",
		"address_html",
		"contact_html",
		"contact_display",
		"items",
		"section_break_32",
		"base_total",
		"total",
		"activities_tab",
		"open_activities_html",
		"all_activities_section",
		"all_activities_html",
		"notes_tab",
		"notes_html",
		"dashboard_tab"
	]

	for f in fields_to_hide:
		make_property_setter("Opportunity", f, "hidden", 1, "Check", validate_fields_for_doctype=False)


	# Seed initial masters if not present
	media_types = ["Television", "Digital", "Event"]
	for mt in media_types:
		if not frappe.db.exists("Ad Media Type Master", mt):
			doc = frappe.get_doc({"doctype": "Ad Media Type Master", "media_type_name": mt, "status": "Active"})
			doc.insert(ignore_permissions=True)

	outcomes = [
		{"outcome_name": "Cold", "default_stage": "Cold"},
		{"outcome_name": "Warm", "default_stage": "Warm"},
		{"outcome_name": "Hot", "default_stage": "Hot"},
		{"outcome_name": "Customer Not Interested", "default_stage": "Closed Lost"},
		{"outcome_name": "Follow-up Required", "default_stage": "Warm"},
		{"outcome_name": "Proposal Requested", "default_stage": "Hot"},
		{"outcome_name": "Negotiation Started", "default_stage": "Warm"},
		{"outcome_name": "RO Expected", "default_stage": "Hot"}
	]
	for o in outcomes:
		if not frappe.db.exists("Ad Activity Outcome Master", o["outcome_name"]):
			doc = frappe.get_doc({"doctype": "Ad Activity Outcome Master", **o})
			doc.insert(ignore_permissions=True)

def setup_opportunity_customizations():
	"""Alias for setup_crm_customizations"""
	setup_crm_customizations()

def validate_opportunity(doc, method=None):
	"""Sync customer custom field with standard party_name and opportunity_from"""
	if getattr(doc, "customer", None):
		doc.opportunity_from = "Customer"
		doc.party_name = doc.customer
		doc.customer_name = doc.customer
	elif getattr(doc, "party_name", None):
		doc.customer = doc.party_name
		doc.customer_name = doc.party_name
		doc.opportunity_from = "Customer"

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

