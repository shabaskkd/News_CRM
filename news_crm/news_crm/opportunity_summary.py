import frappe

@frappe.whitelist()
def get_opportunity_summary(opportunity):
	if not opportunity:
		return {"opportunity": {}, "activities": [], "proposals": [], "release_orders": []}

	opp = frappe.get_doc("Opportunity", opportunity)
	
	try:
		activities = frappe.get_all("Sales Meeting Register", 
			filters={"opportunity": opportunity},
			fields=["name", "activity_type", "activity_datetime", "executive", "outcome", "notes", "departure_location", "destination_location", "total_distance"],
			order_by="activity_datetime desc"
		)
	except Exception as e:
		frappe.log_error(f"Error fetching Sales Meeting Register for {opportunity}: {e}")
		activities = []

	try:
		proposals = frappe.get_all("Ad Proposal",
			filters={"opportunity": opportunity},
			fields=["name", "proposal_version", "proposal_date", "final_amount", "proposal_status", "is_finalized"],
			order_by="creation desc"
		)
	except Exception as e:
		frappe.log_error(f"Error fetching Ad Proposal for {opportunity}: {e}")
		proposals = []

	try:
		ros = frappe.get_all("Ad Release Order",
			filters={"opportunity": opportunity},
			fields=["name", "ro_number", "ro_date", "total_ro_amount", "ro_status"],
			order_by="ro_date desc"
		)
	except Exception as e:
		frappe.log_error(f"Error fetching Ad Release Order for {opportunity}: {e}")
		ros = []

	return {
		"opportunity": {
			"name": opp.name,
			"campaign_name": getattr(opp, "ad_campaign_name", None) or opp.title or opp.name,
			"customer": getattr(opp, "customer", None) or opp.party_name or getattr(opp, "customer_name", None),
			"agency": None,
			"media_type": getattr(opp, "media_type", None) or "Television",
			"stage": opp.status,
			"executive": getattr(opp, "executive", None) or opp.opportunity_owner
		},
		"activities": activities,
		"proposals": proposals,
		"release_orders": ros
	}
