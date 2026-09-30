import frappe
from frappe import _

def execute(filters=None):
	columns = [
		{"fieldname": "agency", "label": _("Agency"), "fieldtype": "Link", "options": "Customer", "width": 200},
		{"fieldname": "agency_name", "label": _("Agency Name"), "fieldtype": "Data", "width": 200},
		{"fieldname": "total_campaigns", "label": _("Total Campaigns"), "fieldtype": "Int", "width": 120},
		{"fieldname": "booked_value", "label": _("Booked RO Value"), "fieldtype": "Currency", "width": 150},
		{"fieldname": "invoiced_amount", "label": _("Invoiced Amount"), "fieldtype": "Currency", "width": 150},
		{"fieldname": "agency_commission", "label": _("Agency Commission"), "fieldtype": "Currency", "width": 150},
		{"fieldname": "net_revenue", "label": _("Net Revenue"), "fieldtype": "Currency", "width": 150}
	]

	data = []
	agencies = frappe.get_all("Customer", filters={"is_agency": 1}, fields=["name", "customer_name", "agency_commission_rate"])

	for ag in agencies:
		opp_count = frappe.db.count("Opportunity", {"agency": ag.name}) if frappe.get_meta("Opportunity").has_field("agency") else frappe.db.count("Opportunity", {"party_name": ag.name})
		
		# Total RO Value
		ro_sum = frappe.db.sql("""
			SELECT SUM(total_ro_amount) FROM `tabAd Release Order`
			WHERE agency = %s AND ro_status IN ('Verified', 'Approved')
		""", (ag.name,))[0][0] or 0.0

		inv_sum = frappe.db.sql("""
			SELECT SUM(grand_total) FROM `tabSales Invoice`
			WHERE customer = %s AND docstatus = 1
		""", (ag.name,))[0][0] or 0.0

		comm_rate = ag.agency_commission_rate or 15.0
		comm_amt = (ro_sum * comm_rate) / 100.0
		net = ro_sum - comm_amt

		if opp_count > 0 or ro_sum > 0:
			data.append({
				"agency": ag.name,
				"agency_name": ag.customer_name,
				"total_campaigns": opp_count,
				"booked_value": ro_sum,
				"invoiced_amount": inv_sum,
				"agency_commission": comm_amt,
				"net_revenue": net
			})

	return columns, data
