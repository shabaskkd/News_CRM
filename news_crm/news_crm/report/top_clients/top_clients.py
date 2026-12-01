import frappe
from frappe import _

def execute(filters=None):
	columns = [
		{"fieldname": "rank", "label": _("Rank"), "fieldtype": "Int", "width": 80},
		{"fieldname": "client", "label": _("Client"), "fieldtype": "Link", "options": "Customer", "width": 200},
		{"fieldname": "client_name", "label": _("Client Name"), "fieldtype": "Data", "width": 200},
		{"fieldname": "category", "label": _("Category"), "fieldtype": "Data", "width": 140},
		{"fieldname": "total_campaigns", "label": _("Total Campaigns"), "fieldtype": "Int", "width": 120},
		{"fieldname": "total_revenue", "label": _("Total Revenue"), "fieldtype": "Currency", "width": 180}
	]

	res = frappe.db.sql("""
		SELECT client, customer.customer_name as client_name, customer.client_category as category, COUNT(ro.name) as total_campaigns, SUM(ro.total_ro_amount) as total_revenue
		FROM `tabAd Release Order` ro
		JOIN `tabCustomer` customer ON customer.name = ro.client
		WHERE ro.ro_status IN ('Verified', 'Approved')
		GROUP BY ro.client, customer.customer_name, customer.client_category
		ORDER BY total_revenue DESC
		LIMIT 20
	""", as_dict=True)

	data = []
	for idx, row in enumerate(res, start=1):
		row["rank"] = idx
		row["category"] = row["category"] or "General"
		data.append(row)

	return columns, data
