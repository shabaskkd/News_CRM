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
	if not agencies:
		return columns, data

	agency_names = [ag.name for ag in agencies]
	inv_rows = frappe.db.sql("""
		SELECT customer, COUNT(name) as cnt, IFNULL(SUM(grand_total), 0) as inv, IFNULL(SUM(outstanding_amount), 0) as out_amt
		FROM `tabSales Invoice`
		WHERE customer IN %(agencies)s AND docstatus = 1
		GROUP BY customer
	""", {"agencies": agency_names}, as_dict=True)
	inv_map = {r.customer: r for r in inv_rows}

	for ag in agencies:
		r = inv_map.get(ag.name)
		cnt = int(r.cnt) if r else 0
		inv = float(r.inv) if r else 0.0
		out = float(r.out_amt) if r else 0.0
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
