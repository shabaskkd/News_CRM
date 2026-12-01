# Copyright (c) 2026, shabas and contributors
# See license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestSalesMeetingRegister(IntegrationTestCase):
	def test_primary_link_fields_indexed(self):
		meta = frappe.get_meta("Sales Meeting Register")
		for fieldname in ("opportunity", "customer", "executive"):
			df = meta.get_field(fieldname)
			if df:
				self.assertEqual(df.search_index, 1, f"{fieldname} should have search_index=1")

	def test_opportunity_summary_blocks_guest(self):
		from news_crm.news_crm.opportunity_summary import get_opportunity_summary

		self.assertEqual(get_opportunity_summary(None)["activities"], [])
