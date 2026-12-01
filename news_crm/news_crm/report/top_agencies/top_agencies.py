import frappe
from frappe import _

def execute(filters=None):
	columns = [
		{"fieldname": "rank", "label": _("Rank"), "fieldtype": "Int", "width": 80},
		{"fieldname": "agency", "label": _("Agency"), "fieldtype": "Link", "options": "Customer", "width": 200},
		{"fieldname": "agency_name", "label": _("Agency Name"), "fieldtype": "Data", "width": 200},
		{"fieldname": "total_ros", "label": _("Total ROs"), "fieldtype": "Int", "width": 100},
		{"fieldname": "total_revenue", "label": _("Total Revenue"), "fieldtype": "Currency", "width": 180}
	]

	res = frappe.db.sql("""
		SELECT agency, customer.customer_name as agency_name, COUNT(ro.name) as total_ros, SUM(ro.total_ro_amount) as total_revenue
		FROM `tabAd Release Order` ro
		JOIN `tabCustomer` customer ON customer.name = ro.agency
		WHERE ro.ro_status IN ('Verified', 'Approved')
		GROUP BY ro.agency, customer.customer_name
		ORDER BY total_revenue DESC
		LIMIT 20
	""", as_dict=True)

	data = []
	for idx, row in enumerate(res, start=1):
		row["rank"] = idx
		data.append(row)

	return columns, data
