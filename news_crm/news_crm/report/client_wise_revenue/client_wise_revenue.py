import frappe
from frappe import _

def execute(filters=None):
	columns = [
		{"fieldname": "client", "label": _("Client"), "fieldtype": "Link", "options": "Customer", "width": 200},
		{"fieldname": "client_name", "label": _("Client Name"), "fieldtype": "Data", "width": 200},
		{"fieldname": "category", "label": _("Category"), "fieldtype": "Data", "width": 140},
		{"fieldname": "total_opportunities", "label": _("Total Opportunities"), "fieldtype": "Int", "width": 120},
		{"fieldname": "ro_value", "label": _("RO Value"), "fieldtype": "Currency", "width": 150},
		{"fieldname": "invoiced_amount", "label": _("Invoiced Amount"), "fieldtype": "Currency", "width": 150},
		{"fieldname": "outstanding_amount", "label": _("Outstanding Amount"), "fieldtype": "Currency", "width": 150}
	]

	data = []
	clients = frappe.get_all("Customer", filters={"is_client": 1}, fields=["name", "customer_name", "client_category"])
	if not clients:
		return columns, data

	client_names = [c.name for c in clients]
	opp_counts = dict(frappe.db.sql("""
		SELECT party_name, COUNT(name)
		FROM `tabOpportunity`
		WHERE party_name IN %(clients)s
		GROUP BY party_name
	""", {"clients": client_names}))

	ro_rows = frappe.db.sql("""
		SELECT COALESCE(NULLIF(client, ''), customer) as party, IFNULL(SUM(total_ro_amount), 0) as total_ro
		FROM `tabAd Release Order`
		WHERE (client IN %(clients)s OR customer IN %(clients)s)
			AND ro_status IN ('Verified', 'Approved')
		GROUP BY party
	""", {"clients": client_names})
	ro_sums = dict(ro_rows)

	inv_rows = frappe.db.sql("""
		SELECT customer, IFNULL(SUM(grand_total), 0) as inv_tot, IFNULL(SUM(outstanding_amount), 0) as out_tot
		FROM `tabSales Invoice`
		WHERE customer IN %(clients)s AND docstatus = 1
		GROUP BY customer
	""", {"clients": client_names}, as_dict=True)
	inv_map = {r.customer: r for r in inv_rows}

	for c in clients:
		opp_count = opp_counts.get(c.name, 0)
		ro_sum = float(ro_sums.get(c.name) or 0.0)
		inv_row = inv_map.get(c.name)
		inv_tot = float(inv_row.inv_tot) if inv_row else 0.0
		out_tot = float(inv_row.out_tot) if inv_row else 0.0

		if opp_count > 0 or ro_sum > 0 or inv_tot > 0:
			data.append({
				"client": c.name,
				"client_name": c.customer_name,
				"category": c.client_category or "Unassigned",
				"total_opportunities": opp_count,
				"ro_value": ro_sum,
				"invoiced_amount": inv_tot,
				"outstanding_amount": out_tot
			})

	return columns, data
