import frappe


def execute():
	"""One-time backfill of default party_type on Executive records."""
	if frappe.db.table_exists("Executive") and frappe.db.has_column("Executive", "party_type"):
		frappe.db.sql(
			"""
			UPDATE `tabExecutive`
			SET `party_type` = 'Employee'
			WHERE (`party_type` IS NULL OR `party_type` = '')
			"""
		)
