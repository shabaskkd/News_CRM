import frappe

@frappe.whitelist()
def get_executive_dashboard(user=None):
	"""Returns executive metrics: active customers, opportunities by status, followups, won/lost value, revenue, collection"""
	frappe.has_permission("Opportunity", "read", throw=True)
	frappe.has_permission("Sales Invoice", "read", throw=True)
	frappe.has_permission("Sales Meeting Register", "read", throw=True)
	frappe.has_permission("Ad Release Order", "read", throw=True)
	frappe.has_permission("Ad Proposal", "read", throw=True)
	if not user:
		user = frappe.session.user

	active_customers = frappe.db.count("Customer", {"disabled": 0})
	
	opp_by_stage = frappe.db.sql("""
		SELECT status as stage, COUNT(name) as count, SUM(opportunity_amount) as total_val
		FROM `tabOpportunity`
		GROUP BY status
	""", as_dict=True)

	temp_breakdown = frappe.db.sql("""
		SELECT status as temperature, COUNT(name) as count
		FROM `tabOpportunity`
		GROUP BY status
	""", as_dict=True)

	followups_due = frappe.db.sql("""
		SELECT name, opportunity, customer, next_follow_up_date as next_followup_date, activity_type
		FROM `tabSales Meeting Register`
		WHERE next_follow_up_date >= CURDATE()
		ORDER BY next_follow_up_date ASC
		LIMIT 10
	""", as_dict=True)

	ro_pending = frappe.db.count("Ad Release Order", {"ro_status": "Draft"})
	proposals_pending = frappe.db.count("Ad Proposal", {"proposal_status": "Pending Approval"})

	financials = frappe.db.sql("""
		SELECT 
			SUM(CASE WHEN status = 'Closed Won' THEN opportunity_amount ELSE 0 END) as won_val,
			SUM(CASE WHEN status = 'Closed Lost' THEN opportunity_amount ELSE 0 END) as lost_val
		FROM `tabOpportunity`
	""", as_dict=True)[0]

	rev_coll = frappe.db.sql("""
		SELECT 
			SUM(grand_total) as invoiced_revenue,
			SUM(grand_total - outstanding_amount) as collection,
			SUM(outstanding_amount) as outstanding
		FROM `tabSales Invoice`
		WHERE docstatus = 1
	""", as_dict=True)[0]

	return {
		"active_customers": active_customers,
		"opp_by_stage": opp_by_stage,
		"temp_breakdown": temp_breakdown,
		"followups_due": followups_due,
		"ro_pending": ro_pending,
		"proposals_pending": proposals_pending,
		"financials": financials,
		"revenue_collection": rev_coll
	}

@frappe.whitelist()
def get_management_dashboard():
	"""Returns management analytics: region-wise, media-wise revenue, conversion rates"""
	frappe.has_permission("Ad Proposal", "read", throw=True)
	frappe.has_permission("Opportunity", "read", throw=True)
	media_revenue = frappe.db.sql("""
		SELECT media_type, SUM(final_amount) as revenue
		FROM `tabAd Proposal`
		WHERE proposal_status IN ('Finalized', 'Accepted')
		GROUP BY media_type
	""", as_dict=True)

	region_perf = frappe.db.sql("""
		SELECT territory as region, COUNT(name) as total_opps, SUM(opportunity_amount) as total_val
		FROM `tabOpportunity`
		WHERE territory IS NOT NULL AND territory != ''
		GROUP BY territory
	""", as_dict=True)

	conversion = {
		"total_opps": frappe.db.count("Opportunity"),
		"proposal_sent": frappe.db.count("Opportunity", {"status": "Proposal Sent"}),
		"ro_received": frappe.db.count("Opportunity", {"status": "RO Received"}),
		"won": frappe.db.count("Opportunity", {"status": "Closed Won"})
	}

	return {
		"media_revenue": media_revenue,
		"region_performance": region_perf,
		"conversion": conversion
	}

@frappe.whitelist()
def get_scheduling_dashboard():
	"""Returns scheduling inventory & telecast metrics"""
	frappe.has_permission("Ad Property Master", "read", throw=True)
	properties = frappe.get_list("Ad Property Master",
		fields=["property_name", "media_type", "standard_rate", "status"],
		limit_page_length=200,
	)

	return {
		"properties": properties,
		"today_schedules": [],
		"exceptions": []
	}
