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
