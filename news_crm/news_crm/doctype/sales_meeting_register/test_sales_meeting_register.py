# Copyright (c) 2026, Shabas Ahammed (shabaseravannur3@gmail.com) and contributors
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

	def test_opportunity_summary_and_crm_apis_block_guest(self):
		from news_crm.news_crm.opportunity_summary import get_opportunity_summary
		from news_crm.news_crm.doctype.ad_release_order.ad_release_order import get_executive_details
		from news_crm.news_crm.doctype.ad_proposal.ad_proposal import get_next_proposal_version
		from news_crm.news_crm.doctype.sales_meeting_register.sales_meeting_register import (
			calculate_sales_meeting_batta,
		)

		self.assertEqual(get_opportunity_summary(None)["activities"], [])
		prev_user = frappe.session.user
		try:
			frappe.set_user("Guest")
			with self.assertRaises(frappe.PermissionError):
				get_executive_details("EXEC-001")
			with self.assertRaises(frappe.PermissionError):
				get_next_proposal_version("OPP-001")
			with self.assertRaises(frappe.PermissionError):
				calculate_sales_meeting_batta()
		finally:
			frappe.set_user(prev_user)
