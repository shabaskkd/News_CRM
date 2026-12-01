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
	if not agencies:
		return columns, data

	agency_names = [ag.name for ag in agencies]
	opp_field = "agency" if frappe.get_meta("Opportunity").has_field("agency") else "party_name"
	opp_counts = dict(frappe.db.sql(f"""
		SELECT `{opp_field}`, COUNT(name)
		FROM `tabOpportunity`
		WHERE `{opp_field}` IN %(agencies)s
		GROUP BY `{opp_field}`
	""", {"agencies": agency_names}))

	ro_sums = dict(frappe.db.sql("""
		SELECT agency, IFNULL(SUM(total_ro_amount), 0)
		FROM `tabAd Release Order`
		WHERE agency IN %(agencies)s AND ro_status IN ('Verified', 'Approved')
		GROUP BY agency
	""", {"agencies": agency_names}))

	inv_sums = dict(frappe.db.sql("""
		SELECT customer, IFNULL(SUM(grand_total), 0)
		FROM `tabSales Invoice`
		WHERE customer IN %(agencies)s AND docstatus = 1
		GROUP BY customer
	""", {"agencies": agency_names}))

	for ag in agencies:
		opp_count = opp_counts.get(ag.name, 0)
		ro_sum = float(ro_sums.get(ag.name) or 0.0)
		inv_sum = float(inv_sums.get(ag.name) or 0.0)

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
