import frappe
from frappe.tests import IntegrationTestCase


class TestNewsCRMValidation(IntegrationTestCase):
	def test_hooks_use_after_install_not_after_migrate(self):
		self.assertFalse(frappe.get_hooks("after_migrate", app_name="news_crm"))
		self.assertTrue(frappe.get_hooks("after_install", app_name="news_crm"))

	def test_doc_events_resolve(self):
		doc_events = frappe.get_hooks("doc_events", app_name="news_crm")
		for dt_hooks in doc_events.values():
			for paths in dt_hooks.values():
				for path in (paths if isinstance(paths, list) else [paths]):
					self.assertTrue(callable(frappe.get_attr(path)))

	def test_crm_setup_and_validation_separated(self):
		from news_crm.news_crm import crm_setup, customer_validation
		self.assertTrue(callable(crm_setup.setup_crm_customizations))
		self.assertTrue(callable(customer_validation.validate_customer))
		self.assertTrue(callable(customer_validation.validate_opportunity))

	def test_dashboards_block_guest(self):
		from news_crm.news_crm.dashboards import get_executive_dashboard, get_management_dashboard, get_scheduling_dashboard
		prev_user = frappe.session.user
		try:
			frappe.set_user("Guest")
			with self.assertRaises(frappe.PermissionError):
				get_executive_dashboard()
			with self.assertRaises(frappe.PermissionError):
				get_management_dashboard()
			with self.assertRaises(frappe.PermissionError):
				get_scheduling_dashboard()
		finally:
			frappe.set_user(prev_user)

	def test_reports_execute_cleanly(self):
		from news_crm.news_crm.report.agency_commission.agency_commission import execute as comm_exec
		from news_crm.news_crm.report.top_agencies.top_agencies import execute as top_ag_exec
		from news_crm.news_crm.report.top_clients.top_clients import execute as top_cl_exec
		from news_crm.news_crm.report.agency_wise_revenue.agency_wise_revenue import execute as ag_rev_exec
		from news_crm.news_crm.report.client_wise_revenue.client_wise_revenue import execute as cl_rev_exec
		from news_crm.news_crm.report.agency_wise_outstanding.agency_wise_outstanding import execute as ag_out_exec

		for fn in (comm_exec, top_ag_exec, top_cl_exec, ag_rev_exec, cl_rev_exec, ag_out_exec):
			cols, data = fn(None)
			self.assertIsInstance(cols, list)
			self.assertIsInstance(data, list)
