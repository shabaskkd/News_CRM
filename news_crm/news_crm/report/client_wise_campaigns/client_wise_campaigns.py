import frappe
from frappe import _

def execute(filters=None):
	columns = [
		{"fieldname": "opportunity", "label": _("Opportunity ID"), "fieldtype": "Link", "options": "Opportunity", "width": 160},
		{"fieldname": "campaign_name", "label": _("Campaign Name"), "fieldtype": "Data", "width": 200},
		{"fieldname": "customer", "label": _("Customer"), "fieldtype": "Link", "options": "Customer", "width": 180},
		{"fieldname": "media_type", "label": _("Media Type"), "fieldtype": "Data", "width": 130},
		{"fieldname": "status", "label": _("Status"), "fieldtype": "Data", "width": 130},
		{"fieldname": "executive", "label": _("Executive"), "fieldtype": "Link", "options": "User", "width": 150},
		{"fieldname": "expected_value", "label": _("Expected Value"), "fieldtype": "Currency", "width": 140}
	]

	data = frappe.get_all("Opportunity",
		fields=["name as opportunity", "ad_campaign_name as campaign_name", "customer", "media_type", "status", "executive", "opportunity_amount as expected_value"],
		order_by="creation desc"
	)

	return columns, data
