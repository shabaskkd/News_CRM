import frappe
from frappe import _
from frappe.utils import flt

def execute(filters=None):
	columns = [
		{"fieldname": "ro_name", "label": _("RO ID"), "fieldtype": "Link", "options": "Ad Release Order", "width": 160},
		{"fieldname": "ro_date", "label": _("RO Date"), "fieldtype": "Date", "width": 110},
		{"fieldname": "agency", "label": _("Agency"), "fieldtype": "Link", "options": "Customer", "width": 180},
		{"fieldname": "opportunity", "label": _("Opportunity"), "fieldtype": "Link", "options": "Opportunity", "width": 160},
		{"fieldname": "total_ro_amount", "label": _("RO Gross Amount"), "fieldtype": "Currency", "width": 150},
		{"fieldname": "commission_pct", "label": _("Commission Rate (%)"), "fieldtype": "Percent", "width": 130},
		{"fieldname": "commission_amount", "label": _("Commission Amount"), "fieldtype": "Currency", "width": 150},
		{"fieldname": "net_amount", "label": _("Net Receivable"), "fieldtype": "Currency", "width": 150}
	]

	ros = frappe.get_all("Ad Release Order",
		filters={"ro_status": ["in", ["Verified", "Approved"]]},
		fields=["name as ro_name", "ro_date", "agency", "opportunity", "total_ro_amount", "agency_commission_percentage"],
		order_by="ro_date desc",
		limit_page_length=500,
	)

	data = []
	for ro in ros:
		total_ro_amount = flt(ro.total_ro_amount)
		comm_rate = flt(ro.agency_commission_percentage) or 15.0
		comm_amt = (total_ro_amount * comm_rate) / 100.0
		net = total_ro_amount - comm_amt

		data.append({
			"ro_name": ro.ro_name,
			"ro_date": ro.ro_date,
			"agency": ro.agency or "N/A",
			"opportunity": ro.opportunity,
			"total_ro_amount": ro.total_ro_amount,
			"commission_pct": comm_rate,
			"commission_amount": comm_amt,
			"net_amount": net
		})

	return columns, data
