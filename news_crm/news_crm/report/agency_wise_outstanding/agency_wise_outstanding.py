import frappe
from frappe import _

def execute(filters=None):
	columns = [
		{"fieldname": "agency", "label": _("Agency"), "fieldtype": "Link", "options": "Customer", "width": 200},
		{"fieldname": "agency_name", "label": _("Agency Name"), "fieldtype": "Data", "width": 200},
		{"fieldname": "total_invoices", "label": _("Total Invoices"), "fieldtype": "Int", "width": 120},
		{"fieldname": "invoiced_amount", "label": _("Invoiced Amount"), "fieldtype": "Currency", "width": 150},
		{"fieldname": "paid_amount", "label": _("Paid Amount"), "fieldtype": "Currency", "width": 150},
		{"fieldname": "outstanding_amount", "label": _("Outstanding Balance"), "fieldtype": "Currency", "width": 150}
	]

	data = []
	agencies = frappe.get_all("Customer", filters={"is_agency": 1}, fields=["name", "customer_name"])

	for ag in agencies:
		res = frappe.db.sql("""
			SELECT COUNT(name), SUM(grand_total), SUM(outstanding_amount)
			FROM `tabSales Invoice`
			WHERE customer = %s AND docstatus = 1
		""", (ag.name,))

		cnt = res[0][0] or 0
		inv = res[0][1] or 0.0
		out = res[0][2] or 0.0
		paid = inv - out

		if out > 0 or cnt > 0:
			data.append({
				"agency": ag.name,
				"agency_name": ag.customer_name,
				"total_invoices": cnt,
				"invoiced_amount": inv,
				"paid_amount": paid,
				"outstanding_amount": out
			})

	return columns, data
