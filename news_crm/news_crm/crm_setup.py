import frappe
from frappe import _
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
from frappe.custom.doctype.property_setter.property_setter import make_property_setter

def set_or_update_property_setter(doctype, fieldname, property, value, property_type, validate_fields_for_doctype=False):
	filters = {
		"doc_type": doctype,
		"property": property
	}
	if fieldname:
		filters["field_name"] = fieldname
	else:
		filters["doctype_or_field"] = "DocType"

	ps_name = frappe.db.get_value("Property Setter", filters, "name")
	if ps_name:
		frappe.db.set_value("Property Setter", ps_name, "value", str(value))
		frappe.clear_cache(doctype=doctype)
	else:
		try:
			make_property_setter(doctype, fieldname, property, value, property_type, validate_fields_for_doctype=validate_fields_for_doctype)
		except Exception:
			try:
				frappe.get_doc({
					"doctype": "Property Setter",
					"doctype_or_field": "DocField" if fieldname else "DocType",
					"doc_type": doctype,
					"field_name": fieldname or "",
					"property": property,
					"value": str(value),
					"property_type": property_type
				}).insert(ignore_permissions=True)
				frappe.clear_cache(doctype=doctype)
			except Exception as e:
				frappe.log_error(title="Failed to set Property Setter", message=frappe.get_traceback())


def sync_opportunity_status_options(extra_status=None):
	"""Synchronize Opportunity status options and Outcome Master default_stage options with all created outcomes"""
	base_statuses = [
		"Cold",
		"Warm",
		"Hot",
		"Proposal Sent",
		"RO Received",
		"Closed Won",
		"Closed Lost"
	]
	if frappe.db.table_exists("Ad Activity Outcome Master"):
		outcomes = frappe.db.sql("""
			SELECT outcome_name, default_stage 
			FROM `tabAd Activity Outcome Master`
		""", as_dict=True)
		for o in outcomes:
			stage = (o.default_stage or "").strip()
			name = (o.outcome_name or "").strip()
			if stage and stage not in base_statuses:
				base_statuses.append(stage)
			if name and name not in base_statuses:
				base_statuses.append(name)

	if extra_status and extra_status.strip() and extra_status.strip() not in base_statuses:
		base_statuses.append(extra_status.strip())

	options_str = "\n".join(base_statuses)
	set_or_update_property_setter("Opportunity", "status", "options", options_str, "Select", validate_fields_for_doctype=False)
	frappe.clear_cache(doctype="Opportunity")
	frappe.clear_cache(doctype="Ad Activity Outcome Master")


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
		"Branch": [
			{
				"fieldname": "region",
				"fieldtype": "Link",
				"options": "Region",
				"label": "Region",
				"insert_after": "branch",
				"in_list_view": 1,
				"in_standard_filter": 1
			},
			{
				"fieldname": "heads_section",
				"fieldtype": "Section Break",
				"label": "Heads",
				"insert_after": "region"
			},
			{
				"fieldname": "tv_head",
				"fieldtype": "Link",
				"options": "Executive",
				"label": "TV Head",
				"insert_after": "heads_section",
				"in_list_view": 1,
				"in_standard_filter": 1
			},
			{
				"fieldname": "cb_heads_1",
				"fieldtype": "Column Break",
				"insert_after": "tv_head"
			},
			{
				"fieldname": "digital_head",
				"fieldtype": "Link",
				"options": "Executive",
				"label": "Digital Head",
				"insert_after": "cb_heads_1",
				"in_list_view": 1,
				"in_standard_filter": 1
			},
			{
				"fieldname": "cb_heads_2",
				"fieldtype": "Column Break",
				"insert_after": "digital_head"
			},
			{
				"fieldname": "event_head",
				"fieldtype": "Link",
				"options": "Executive",
				"label": "Event Head",
				"insert_after": "cb_heads_2",
				"in_list_view": 1,
				"in_standard_filter": 1
			}
		],
		"Opportunity": [
			# Column 1: Company (standard), Campaign, Platform
			{
				"fieldname": "ad_campaign_name",
				"fieldtype": "Link",
				"options": "Ad Campaign Master",
				"label": "Campaign",
				"insert_after": "company",
				"reqd": 1,
				"read_only": 0,
				"in_list_view": 1,
				"in_standard_filter": 1
			},
			{
				"fieldname": "platform",
				"fieldtype": "Table MultiSelect",
				"options": "Opportunity Platform",
				"label": "Platform",
				"insert_after": "ad_campaign_name",
				"reqd": 1,
				"in_list_view": 0,
				"in_standard_filter": 1
			},
			# Column 2: Column Break, Type, Marketing Client, Marketing Agency, Customer
			{
				"fieldname": "cb_opportunity_col2",
				"fieldtype": "Column Break",
				"insert_after": "platform"
			},
			{
				"fieldname": "party_type",
				"fieldtype": "Select",
				"options": "Client\nAgency",
				"default": "Client",
				"label": "Type",
				"insert_after": "cb_opportunity_col2",
				"reqd": 1,
				"in_list_view": 1,
				"in_standard_filter": 1
			},
			{
				"fieldname": "marketing_client",
				"fieldtype": "Link",
				"options": "Marketing Client",
				"label": "Marketing Client",
				"insert_after": "party_type",
				"depends_on": "eval:doc.party_type=='Client'",
				"mandatory_depends_on": "eval:doc.party_type=='Client'",
				"in_list_view": 1,
				"in_standard_filter": 1
			},
			{
				"fieldname": "marketing_agency",
				"fieldtype": "Link",
				"options": "Marketing Agency",
				"label": "Marketing Agency",
				"insert_after": "marketing_client",
				"depends_on": "eval:doc.party_type=='Agency'",
				"mandatory_depends_on": "eval:doc.party_type=='Agency'",
				"in_list_view": 1,
				"in_standard_filter": 1
			},
			{
				"fieldname": "customer",
				"fieldtype": "Link",
				"options": "Customer",
				"label": "Customer Name",
				"insert_after": "marketing_agency",
				"reqd": 0,
				"hidden": 1
			},
			# Column 3: Column Break, Executive, Region, Status (standard)
			{
				"fieldname": "cb_opportunity_col3",
				"fieldtype": "Column Break",
				"insert_after": "customer"
			},
			{
				"fieldname": "executive",
				"fieldtype": "Link",
				"options": "Executive",
				"label": "Executive",
				"insert_after": "cb_opportunity_col3",
				"in_list_view": 1,
				"default": ""
			},
			{
				"fieldname": "office_unit",
				"fieldtype": "Link",
				"options": "Office Unit",
				"label": "Office Unit",
				"insert_after": "executive",
				"read_only": 0,
				"in_list_view": 1,
				"in_standard_filter": 1
			},
			{
				"fieldname": "branch",
				"fieldtype": "Link",
				"options": "Branch",
				"label": "Branch",
				"insert_after": "office_unit",
				"read_only": 0,
				"in_list_view": 1,
				"in_standard_filter": 1
			},
			{
				"fieldname": "region",
				"fieldtype": "Link",
				"options": "Region",
				"label": "Region",
				"insert_after": "branch",
				"read_only": 0,
				"in_list_view": 1,
				"in_standard_filter": 1
			},
			{
				"fieldname": "next_follow_up_date",
				"fieldtype": "Date",
				"label": "Next Follow Up Date",
				"insert_after": "region",
				"read_only": 0,
				"in_list_view": 1,
				"in_standard_filter": 1
			},
			# Section Break for Stream
			{
				"fieldname": "sb_activities_stream",
				"fieldtype": "Section Break",
				"label": "Activities, Proposals, RO & Booking Orders",
				"insert_after": "status"
			},
			{
				"fieldname": "activity_html",
				"fieldtype": "HTML",
				"insert_after": "sb_activities_stream"
			}
		]
	}
	for obsolete_cf in [
		"cb_opportunity_main", "media_category", "ad_campaign", "media_types", "media_type",
		"cb_s1_1", "cb_s1_2", "sb_region_party", "cb_s2_1", "sb_media_status", "cb_s3_1"
	]:
		if frappe.db.exists("Custom Field", {"dt": "Opportunity", "fieldname": obsolete_cf}):
			frappe.delete_doc("Custom Field", frappe.db.get_value("Custom Field", {"dt": "Opportunity", "fieldname": obsolete_cf}, "name"), force=True)
	create_custom_fields(custom_fields, ignore_validate=True)

	# Customize status field on Opportunity (initial stage is Cold, default read-only)
	sync_opportunity_status_options()
	set_or_update_property_setter("Opportunity", "status", "default", "Cold", "Select", validate_fields_for_doctype=False)
	set_or_update_property_setter("Opportunity", "status", "read_only", 1, "Check", validate_fields_for_doctype=False)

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
		("opportunity_amount", "reqd", 0, "Check"),
		]

	for field, prop, val, ptype in hidden_reqd_fixes:
		set_or_update_property_setter("Opportunity", field, prop, val, ptype, validate_fields_for_doctype=False)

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
		"dashboard_tab",
		"utm_analytics_section",
		"utm_source",
		"utm_medium",
		"utm_campaign",
		"utm_content"
	]

	for f in fields_to_hide:
		set_or_update_property_setter("Opportunity", f, "hidden", 1, "Check", validate_fields_for_doctype=False)

	# Ensure company is NOT hidden on Opportunity, is required, and is read-only
	set_or_update_property_setter("Opportunity", "company", "hidden", 0, "Check", validate_fields_for_doctype=False)
	set_or_update_property_setter("Opportunity", "company", "reqd", 1, "Check", validate_fields_for_doctype=False)
	set_or_update_property_setter("Opportunity", "company", "read_only", 1, "Check", validate_fields_for_doctype=False)

	# Ensure ad_campaign_name is NOT read_only
	if frappe.db.exists("Custom Field", "Opportunity-ad_campaign_name"):
		frappe.db.set_value("Custom Field", "Opportunity-ad_campaign_name", "read_only", 0)

	# Update Opportunity field_order property setter with exact 3-column layout
	desired_field_order = [
		"naming_series",
		"company",
		"ad_campaign_name",
		"platform",
		"cb_opportunity_col2",
		"party_type",
		"marketing_client",
		"marketing_agency",
		"customer",
		"cb_opportunity_col3",
		"executive",
		"office_unit",
		"branch",
		"region",
		"status",
		"sb_activities_stream",
		"activity_html"
	]
	fo_ps = frappe.db.get_value("Property Setter", {"doc_type": "Opportunity", "property": "field_order"}, "name")
	if fo_ps:
		import json
		current_order = frappe.db.get_value("Property Setter", fo_ps, "value")
		order_list = json.loads(current_order) if current_order else []
		obsolete_fields = [
			"cb_opportunity_main", "cb_s1_1", "cb_s1_2", "sb_region_party",
			"cb_s2_1", "sb_media_status", "cb_s3_1"
		]
		remaining = [f for f in order_list if f not in desired_field_order and f not in obsolete_fields]
		final_order = desired_field_order + remaining
		frappe.db.set_value("Property Setter", fo_ps, "value", json.dumps(final_order))

	# Ensure executive custom field does not have default='user' which breaks link validation
	frappe.db.sql("""
		UPDATE `tabCustom Field`
		SET `default` = NULL
		WHERE dt = 'Opportunity' AND fieldname = 'executive' AND `default` = 'user'
	""")

	# Ensure legacy custom fields pointing to Region now point to Office Unit and are positioned prominently
	for dt, insert_after_field in [("Sales Invoice", "customer"), ("Quotation", "party_name"), ("Sales Order", "customer")]:
		if frappe.db.exists("Custom Field", f"{dt}-region"):
			frappe.db.set_value("Custom Field", f"{dt}-region", {
				"options": "Office Unit",
				"label": "Office Unit",
				"insert_after": insert_after_field,
				"in_list_view": 1,
				"in_standard_filter": 1,
				"hidden": 0
			}, update_modified=False)

	# Ensure media_type custom field is not mandatory (since multi-select media_types is used)
	frappe.db.sql("""
		UPDATE `tabCustom Field`
		SET `reqd` = 0
		WHERE dt = 'Opportunity' AND fieldname = 'media_type'
	""")

	# Update field_order for Customer to remove region if present
	cust_fo_val = frappe.db.get_value("Property Setter", {"doc_type": "Customer", "property": "field_order"}, "value")
	if cust_fo_val:
		import json
		cust_fo = json.loads(cust_fo_val)
		if "region" in cust_fo:
			cust_fo.remove("region")
			set_or_update_property_setter("Customer", None, "field_order", json.dumps(cust_fo), "Data", validate_fields_for_doctype=False)

	# Update field_order for Sales Invoice to include region (Office Unit) right after customer
	si_fo_val = frappe.db.get_value("Property Setter", {"doc_type": "Sales Invoice", "property": "field_order"}, "value")
	if si_fo_val:
		import json
		si_fo = json.loads(si_fo_val)
		if "region" in si_fo:
			si_fo.remove("region")
		if "customer" in si_fo:
			idx = si_fo.index("customer") + 1
			si_fo.insert(idx, "region")
		else:
			si_fo.append("region")
		set_or_update_property_setter("Sales Invoice", None, "field_order", json.dumps(si_fo), "Data", validate_fields_for_doctype=False)

	# Seed initial masters if not present

	outcomes = [
		{"outcome_name": "Cold", "default_stage": "Cold"},
		{"outcome_name": "Warm", "default_stage": "Warm"},
		{"outcome_name": "Hot", "default_stage": "Hot"},
		{"outcome_name": "Customer Not Interested", "default_stage": "Customer Not Interested"},
		{"outcome_name": "Follow-up Required", "default_stage": "Follow-up Required"},
		{"outcome_name": "Proposal Requested", "default_stage": "Proposal Requested"},
		{"outcome_name": "Negotiation Started", "default_stage": "Negotiation Started"},
		{"outcome_name": "RO Expected", "default_stage": "RO Expected"}
	]
	for o in outcomes:
		if not frappe.db.exists("Ad Activity Outcome Master", o["outcome_name"]):
			doc = frappe.get_doc({"doctype": "Ad Activity Outcome Master", **o})
			doc.insert(ignore_permissions=True)
		else:
			frappe.db.set_value("Ad Activity Outcome Master", o["outcome_name"], "default_stage", o["default_stage"])

	# Sync Opportunity status and next_follow_up_date for each Opportunity based on its latest created meeting
	frappe.db.sql("""
		UPDATE `tabOpportunity` opp
		SET opp.status = COALESCE(
			(
				SELECT COALESCE(om.default_stage, smr.outcome)
				FROM `tabSales Meeting Register` smr
				LEFT JOIN `tabAd Activity Outcome Master` om ON om.name = smr.outcome
				WHERE smr.opportunity = opp.name AND smr.docstatus < 2
				ORDER BY smr.creation DESC
				LIMIT 1
			),
			'Cold'
		),
		opp.next_follow_up_date = (
			SELECT smr.next_follow_up_date
			FROM `tabSales Meeting Register` smr
			WHERE smr.opportunity = opp.name AND smr.docstatus < 2 AND smr.next_follow_up_date IS NOT NULL
			ORDER BY smr.creation DESC
			LIMIT 1
		)
		WHERE EXISTS (
			SELECT 1 FROM `tabSales Meeting Register` smr WHERE smr.opportunity = opp.name AND smr.docstatus < 2
		)
	""")

	# Execute zero-data-loss migration for existing records
	migrate_existing_crm_data()


def setup_opportunity_customizations():
	"""Alias for setup_crm_customizations"""
	setup_crm_customizations()


def migrate_existing_crm_data():
	"""Migrate existing Opportunity, Activity, Proposal, RO, Customer, SI records without data loss"""
	try:
		# 1. Update existing Opportunities
		for opp in frappe.get_all("Opportunity", fields=["name", "party_name", "customer", "party_type", "marketing_client", "marketing_agency", "media_type"]):
			needs_save = False
			doc = frappe.get_doc("Opportunity", opp.name)
			if not doc.party_type:
				doc.party_type = "Client"
				needs_save = True

			party = doc.party_name or doc.customer
			if party and not doc.marketing_client and not doc.marketing_agency:
				if not frappe.db.exists("Marketing Client", party):
					mc = frappe.get_doc({
						"doctype": "Marketing Client",
						"marketing_client_name": party,
						"status": "Active"
					})
					mc.insert(ignore_permissions=True)
				doc.marketing_client = party
				needs_save = True

			if not doc.get("media_types") and doc.media_type:
				doc.media_types = doc.media_type
				needs_save = True

			if needs_save:
				doc.flags.ignore_mandatory = True
				doc.save(ignore_permissions=True)

		# Region creation skipped (managed manually)

		# 3. Connect all legacy region data to office_unit across Customer, Sales Invoice, Quotation, Sales Order
		allowed_tables = {
			"Customer": "tabCustomer",
			"Sales Invoice": "tabSales Invoice",
			"Quotation": "tabQuotation",
			"Sales Order": "tabSales Order",
		}
		for dt, tbl in allowed_tables.items():
			if frappe.db.table_exists(dt) and frappe.db.has_column(dt, "office_unit") and frappe.db.has_column(dt, "region"):
				update_sql_1 = f"""
					UPDATE `{tbl}`
					SET `office_unit` = `region`
					WHERE (`office_unit` IS NULL OR `office_unit` = '')
					AND `region` IS NOT NULL AND `region` != ''
				"""
				frappe.db.sql(update_sql_1)
				update_sql_2 = f"""
					UPDATE `{tbl}`
					SET `region` = `office_unit`
					WHERE (`region` IS NULL OR `region` = '')
					AND `office_unit` IS NOT NULL AND `office_unit` != ''
				"""
				frappe.db.sql(update_sql_2)

		# 4. Backfill any Sales Invoices, Quotations, and Sales Orders with missing region from Customer
		if frappe.db.has_column("Customer", "region"):
			frappe.db.sql("""
				UPDATE `tabSales Invoice` si
				JOIN `tabCustomer` c ON c.name = si.customer
				SET si.region = c.region
				WHERE (si.region IS NULL OR si.region = '')
				AND c.region IS NOT NULL AND c.region != ''
			""")
			frappe.db.sql("""
				UPDATE `tabQuotation` q
				JOIN `tabCustomer` c ON c.name = q.party_name
				SET q.region = c.region
				WHERE (q.region IS NULL OR q.region = '')
				AND c.region IS NOT NULL AND c.region != ''
			""")
			frappe.db.sql("""
				UPDATE `tabSales Order` so
				JOIN `tabCustomer` c ON c.name = so.customer
				SET so.region = c.region
				WHERE (so.region IS NULL OR so.region = '')
				AND c.region IS NOT NULL AND c.region != ''
			""")

		frappe.db.commit()
	except Exception as e:
		frappe.log_error(f"Error in migrate_existing_crm_data: {str(e)}")


