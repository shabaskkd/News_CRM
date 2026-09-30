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

	for c in clients:
		opp_count = frappe.db.count("Opportunity", {"party_name": c.name})
		
		ro_sum = frappe.db.sql("""
			SELECT SUM(total_ro_amount) FROM `tabAd Release Order`
			WHERE (client = %s OR customer = %s) AND ro_status IN ('Verified', 'Approved')
		""", (c.name, c.name))[0][0] or 0.0

		inv_sum = frappe.db.sql("""
			SELECT SUM(grand_total), SUM(outstanding_amount) FROM `tabSales Invoice`
			WHERE customer = %s AND docstatus = 1
		""", (c.name,))

		inv_tot = inv_sum[0][0] if inv_sum and inv_sum[0][0] else 0.0
		out_tot = inv_sum[0][1] if inv_sum and inv_sum[0][1] else 0.0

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
