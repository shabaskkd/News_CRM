import os, sys
import traceback

os.chdir('/home/erp/frappe-bench/sites')
import frappe
frappe.init(site='mone-erp.mediaonetv.com', sites_path='/home/erp/frappe-bench/sites')
frappe.connect()
frappe.set_user("Administrator")

test_results = []
issues_found = []

def run_tests():
	print("==================================================")
	print("STARTING CRM & AD SALES COMPREHENSIVE TEST SUITE")
	print("==================================================")

	# Reload DocTypes into database
	doctypes_to_reload = [
		"ad_campaign_master",
		"ad_media_type_master",
		"ad_property_master",
		"ad_activity_outcome_master",
		"executive",
		"sales_meeting_register",
		"ad_proposal_line_item",
		"ad_discount_approval_matrix",
		"ad_proposal",
		"ad_proposal_negotiation",
		"ad_release_order"
	]
	for dt in doctypes_to_reload:
		try:
			frappe.reload_doc("news_crm", "doctype", dt, force=True)
			print(f"Reloaded DocType: {dt}")
		except Exception as e:
			print(f"Error reloading {dt}: {e}")

	# 1. Setup CRM Module
	try:
		from news_crm.news_crm.customer_validation import setup_crm_customizations
		setup_crm_customizations()
		test_results.append(("CRM Module Setup", "PASSED"))
	except Exception as e:
		issues_found.append(("CRM Module Setup", str(e), traceback.format_exc()))
		test_results.append(("CRM Module Setup", "FAILED"))

	# 2. Test Customer Creation & Duplicate Validation
	customer_agency_name = "Test Agency Media Corp"
	customer_client_name = "Test Client Brand Corp"

	try:
		if frappe.db.exists("Customer", customer_agency_name):
			frappe.delete_doc("Customer", customer_agency_name, force=True)
		if frappe.db.exists("Customer", customer_client_name):
			frappe.delete_doc("Customer", customer_client_name, force=True)
		frappe.db.commit()

		agency_doc = frappe.get_doc({
			"doctype": "Customer",
			"customer_name": customer_agency_name,
			"customer_type": "Company",
			"customer_group": "Commercial",
			"territory": "All Territories",
			"is_agency": 1,
			"is_client": 0,
			"agency_commission_rate": 15.0,
			"pan_number": "ABCDE1234F"
		}).insert(ignore_permissions=True)

		client_doc = frappe.get_doc({
			"doctype": "Customer",
			"customer_name": customer_client_name,
			"customer_type": "Company",
			"customer_group": "Commercial",
			"is_agency": 0,
			"is_client": 1,
			"client_category": "FMCG",
			"pan_number": "XYZDE5678G"
		}).insert(ignore_permissions=True)

		test_results.append(("Customer Creation (Agency & Client)", "PASSED"))
	except Exception as e:
		issues_found.append(("Customer Creation", str(e), traceback.format_exc()))
		test_results.append(("Customer Creation", "FAILED"))

	# Duplicate Customer Test
	try:
		dup_doc = frappe.get_doc({
			"doctype": "Customer",
			"customer_name": customer_agency_name,
			"customer_type": "Company"
		})
		dup_doc.insert(ignore_permissions=True)
		issues_found.append(("Duplicate Customer Validation", "Duplicate customer was allowed without error!", ""))
		test_results.append(("Duplicate Customer Validation", "FAILED"))
	except frappe.ValidationError:
		test_results.append(("Duplicate Customer Validation", "PASSED"))
	except Exception as e:
		if "already exists" in str(e):
			test_results.append(("Duplicate Customer Validation", "PASSED"))
		else:
			issues_found.append(("Duplicate Customer Validation", str(e), traceback.format_exc()))
			test_results.append(("Duplicate Customer Validation", "FAILED"))

	# 3. Test Ad Campaign Master & Ad Property Master Creation
	campaign_title = "Diwali Festival Campaign 2026"
	try:
		if not frappe.db.exists("Ad Campaign Master", campaign_title):
			frappe.get_doc({
				"doctype": "Ad Campaign Master",
				"campaign_name": campaign_title,
				"status": "Active"
			}).insert(ignore_permissions=True)

		prop_code = "Prime Time News Slot"
		if frappe.db.exists("Ad Property Master", prop_code):
			frappe.delete_doc("Ad Property Master", prop_code, force=True)
		if frappe.db.exists("Ad Property Master", "TV-PRIME-001"):
			frappe.delete_doc("Ad Property Master", "TV-PRIME-001", force=True)
		frappe.db.commit()

		prop = frappe.get_doc({
			"doctype": "Ad Property Master",
			"property_name": prop_code,
			"media_type": "Television",
			"standard_rate": 10000.0,
			"status": "Active"
		}).insert(ignore_permissions=True)
		test_results.append(("Ad Campaign & Property Master Creation", "PASSED"))
	except Exception as e:
		issues_found.append(("Ad Property Master Creation", str(e), traceback.format_exc()))
		test_results.append(("Ad Campaign & Property Master Creation", "FAILED"))

	# 4. Test Standard Opportunity Creation & Activity Workflow
	opp_name = None
	try:
		# Create test Executive
		exec_name = "Thariq Kalam"
		if not frappe.db.exists("Executive", exec_name):
			frappe.get_doc({
				"doctype": "Executive",
				"employee": "1359"
			}).insert(ignore_permissions=True)

		opp = frappe.get_doc({
			"doctype": "Opportunity",
			"customer": customer_client_name,
			"ad_campaign_name": campaign_title,
			"media_type": "Television",
			"executive": exec_name,
			"status": "Cold",
			"opportunity_amount": 500000.0,
			"probability": 60
		}).insert(ignore_permissions=True)

		opp_name = opp.name

		# Create Activity with outcome 'Proposal Requested'
		act = frappe.get_doc({
			"doctype": "Sales Meeting Register",
			"opportunity": opp_name,
			"customer": customer_client_name,
			"activity_type": "Call",
			"activity_datetime": frappe.utils.now_datetime(),
			"executive": exec_name,
			"outcome": "Proposal Requested",
			"notes": "Discussed prime time slots for Diwali campaign"
		}).insert(ignore_permissions=True)

		# Reload Opportunity and verify stage auto-update
		opp.reload()
		if opp.status in ["Hot", "Warm", "Proposal Requested"]:
			test_results.append(("Opportunity Activity & Status Auto-update", "PASSED"))
		else:
			issues_found.append(("Opportunity Activity & Status Auto-update", f"Opportunity status not updated properly, got {opp.status}", ""))
			test_results.append(("Opportunity Activity & Status Auto-update", "FAILED"))
	except Exception as e:
		issues_found.append(("Opportunity Activity", str(e), traceback.format_exc()))
		test_results.append(("Opportunity Activity & Status Auto-update", "FAILED"))

	# 5. Test Ad Proposal Creation & Multi-Tier Discount Approval
	prop_v1_name = None
	try:
		prop_v1 = frappe.get_doc({
			"doctype": "Ad Proposal",
			"proposal_version": "V1",
			"opportunity": opp_name,
			"customer": customer_client_name,
			"agency": customer_agency_name,
			"client": customer_client_name,
			"executive": exec_name,
			"proposal_date": frappe.utils.today(),
			"valid_until": frappe.utils.add_days(frappe.utils.today(), 30),
			"media_type": "Television",
			"currency": "INR",
			"proposal_status": "Draft",
			"items": [
				{
					"property": prop_code,
					"media_type": "Television",
					"quantity": 1,
					"number_of_days": 10,
					"number_of_spots": 5,
					"duration_seconds": 30,
					"standard_rate": 10000.0,
					"discount_percentage": 5.0
				}
			]
		}).insert(ignore_permissions=True)

		prop_v1_name = prop_v1.name

		# Transition Proposal V1 to Sent and then Finalized
		prop_v1.proposal_status = "Sent"
		prop_v1.save(ignore_permissions=True)

		opp.reload()
		if opp.status != "Proposal Sent":
			issues_found.append(("Proposal Sent Opportunity Status Update", f"Expected Proposal Sent, got {opp.status}", ""))

		prop_v1.proposal_status = "Finalized"
		prop_v1.is_finalized = 1
		prop_v1.save(ignore_permissions=True)

		test_results.append(("Ad Proposal Creation & Status Updates", "PASSED"))
	except Exception as e:
		issues_found.append(("Ad Proposal Creation & Approvals", str(e), traceback.format_exc()))
		test_results.append(("Ad Proposal Creation & Status Updates", "FAILED"))

	# 6. Test Proposal Negotiation Logging
	try:
		neg = frappe.get_doc({
			"doctype": "Ad Proposal Negotiation",
			"opportunity": opp_name,
			"proposal_version": prop_v1_name,
			"negotiation_date": frappe.utils.now_datetime(),
			"previous_amount": 475000.0,
			"customer_requested_amount": 420000.0,
			"proposed_amount": 450000.0,
			"discount_requested": 12.0,
			"discount_approved": 8.0,
			"internal_approval_status": "Approved",
			"negotiation_notes": "Customer agreed on revised rate."
		}).insert(ignore_permissions=True)

		test_results.append(("Ad Proposal Negotiation Log", "PASSED"))
	except Exception as e:
		issues_found.append(("Ad Proposal Negotiation Log", str(e), traceback.format_exc()))
		test_results.append(("Ad Proposal Negotiation Log", "FAILED"))

	# 7. Test Release Order (RO) Management
	try:
		ro = frappe.get_doc({
			"doctype": "Ad Release Order",
			"ro_number": "RO-DIWALI-2026-001",
			"ro_date": frappe.utils.today(),
			"opportunity": opp_name,
			"proposal_reference": prop_v1_name,
			"customer": customer_client_name,
			"agency": customer_agency_name,
			"client": customer_client_name,
			"bill_to": "Agency",
			"executive": exec_name,
			"total_ro_amount": 475000.0,
			"ro_status": "Verified"
		}).insert(ignore_permissions=True)

		opp.reload()
		if opp.status != "RO Received":
			issues_found.append(("RO Verified Status Auto-Update", f"Expected RO Received, got {opp.status}", ""))
			test_results.append(("Ad Release Order & RO Received Transition", "FAILED"))
		else:
			test_results.append(("Ad Release Order & RO Received Transition", "PASSED"))
	except Exception as e:
		issues_found.append(("Ad Release Order", str(e), traceback.format_exc()))
		test_results.append(("Ad Release Order & RO Received Transition", "FAILED"))

	# 8. Test Opportunity 360 Summary API
	try:
		from news_crm.news_crm.opportunity_summary import get_opportunity_summary
		summary = get_opportunity_summary(opp_name)
		if "opportunity" in summary and "activities" in summary and "proposals" in summary:
			test_results.append(("Opportunity 360 Summary API", "PASSED"))
		else:
			issues_found.append(("Opportunity 360 Summary API", "Missing key elements in summary response", ""))
			test_results.append(("Opportunity 360 Summary API", "FAILED"))
	except Exception as e:
		issues_found.append(("Opportunity 360 Summary API", str(e), traceback.format_exc()))
		test_results.append(("Opportunity 360 Summary API", "FAILED"))

	# 9. Test Reports Execution
	reports_to_test = [
		("Agency-wise Revenue", "news_crm.news_crm.report.agency_wise_revenue.agency_wise_revenue"),
		("Client-wise Revenue", "news_crm.news_crm.report.client_wise_revenue.client_wise_revenue"),
		("Agency-wise Outstanding", "news_crm.news_crm.report.agency_wise_outstanding.agency_wise_outstanding"),
		("Client-wise Campaigns", "news_crm.news_crm.report.client_wise_campaigns.client_wise_campaigns"),
		("Agency Commission", "news_crm.news_crm.report.agency_commission.agency_commission"),
		("Top Agencies", "news_crm.news_crm.report.top_agencies.top_agencies"),
		("Top Clients", "news_crm.news_crm.report.top_clients.top_clients")
	]

	for rep_name, mod_path in reports_to_test:
		try:
			mod = __import__(mod_path, fromlist=["execute"])
			cols, data = mod.execute()
			test_results.append((f"Report Execution ({rep_name})", "PASSED"))
		except Exception as e:
			issues_found.append((f"Report Execution ({rep_name})", str(e), traceback.format_exc()))
			test_results.append((f"Report Execution ({rep_name})", "FAILED"))

	# 10. Test Dashboard Endpoints
	try:
		from news_crm.news_crm.dashboards import get_executive_dashboard, get_management_dashboard, get_scheduling_dashboard
		exec_dash = get_executive_dashboard()
		mgmt_dash = get_management_dashboard()
		sched_dash = get_scheduling_dashboard()
		test_results.append(("Dashboard Endpoints (Exec, Mgmt, Sched)", "PASSED"))
	except Exception as e:
		issues_found.append(("Dashboard Endpoints", str(e), traceback.format_exc()))
		test_results.append(("Dashboard Endpoints", "FAILED"))

	# Cleanup test data
	try:
		if opp_name:
			# Delete linked meetings, proposals, ROs first
			frappe.db.sql("DELETE FROM `tabSales Meeting Register` WHERE opportunity=%s", (opp_name,))
			frappe.db.sql("DELETE FROM `tabAd Proposal` WHERE opportunity=%s", (opp_name,))
			frappe.db.sql("DELETE FROM `tabAd Release Order` WHERE opportunity=%s", (opp_name,))
			frappe.delete_doc("Opportunity", opp_name, force=True)
		frappe.delete_doc("Customer", customer_agency_name, force=True)
		frappe.delete_doc("Customer", customer_client_name, force=True)
		frappe.db.commit()
	except Exception as e:
		pass

	print("\n==================================================")
	print("TEST RESULTS SUMMARY:")
	print("==================================================")
	for test_name, status in test_results:
		print(f"[{status}] - {test_name}")

	print("\n==================================================")
	print(f"TOTAL TESTS: {len(test_results)} | PASSED: {sum(1 for _, s in test_results if s == 'PASSED')} | FAILED: {len(issues_found)}")
	print("==================================================")

	if issues_found:
		print("\nISSUES DISCOVERED:")
		for item in issues_found:
			print(f"\n--- Issue in: {item[0]} ---")
			print(f"Error Message: {item[1]}")

if __name__ == "__main__":
	run_tests()
