import frappe

@frappe.whitelist()
def get_opportunity_summary(opportunity):
	if not opportunity:
		return {"opportunity": {}, "activities": [], "proposals": [], "release_orders": []}

	opp = frappe.get_doc("Opportunity", opportunity)
	opp.check_permission("read")
	
	try:
		activities = frappe.get_list("Sales Meeting Register", 
			filters={"opportunity": opportunity},
			fields=["name", "activity_type", "activity_datetime", "executive", "outcome", "notes", "departure_location", "destination_location", "total_distance", "next_follow_up_date"],
			order_by="activity_datetime desc",
			limit_page_length=50
		)
	except Exception as e:
		frappe.log_error(title="Opportunity Summary Error", message=f"Error fetching Sales Meeting Register for {opportunity}: {e}")
		activities = []

	try:
		proposals = frappe.get_list("Ad Proposal",
			filters={"opportunity": opportunity},
			fields=["name", "proposal_version", "proposal_date", "final_amount", "proposal_status", "is_finalized"],
			order_by="creation desc",
			limit_page_length=50
		)
	except Exception as e:
		frappe.log_error(title="Opportunity Summary Error", message=f"Error fetching Ad Proposal for {opportunity}: {e}")
		proposals = []

	try:
		ros = frappe.get_list("Ad Release Order",
			filters={"opportunity": opportunity},
			fields=["name", "ro_number", "ro_date", "total_ro_amount", "ro_status"],
			order_by="ro_date desc",
			limit_page_length=50
		)
	except Exception as e:
		frappe.log_error(title="Opportunity Summary Error", message=f"Error fetching Ad Release Order for {opportunity}: {e}")
		ros = []

	try:
		bos = frappe.get_list("Ad Booking Order",
			filters={"opportunity": opportunity},
			fields=["name", "bo_date", "total_bo_amount", "bo_status", "release_order"],
			order_by="bo_date desc",
			limit_page_length=50
		)
	except Exception as e:
		frappe.log_error(title="Opportunity Summary Error", message=f"Error fetching Ad Booking Order for {opportunity}: {e}")
		bos = []

	return {
		"opportunity": {
			"name": opp.name,
			"campaign_name": getattr(opp, "ad_campaign_name", None) or opp.title or opp.name,
			"party_type": getattr(opp, "party_type", None) or "Client",
			"marketing_client": getattr(opp, "marketing_client", None),
			"marketing_agency": getattr(opp, "marketing_agency", None),
			"customer": getattr(opp, "customer", None) or opp.party_name or getattr(opp, "customer_name", None),
			"media_types": [m.media_type for m in opp.get("media_types", [])] if opp.get("media_types") else ([opp.media_type] if getattr(opp, "media_type", None) else []),
			"media_type": getattr(opp, "media_type", None) or "Television",
			"platform": [p.platform for p in opp.get("platform", [])] if opp.get("platform") else [],
			"stage": opp.status,
			"executive": getattr(opp, "executive", None) or opp.opportunity_owner
		},
		"activities": activities,
		"proposals": proposals,
		"release_orders": ros,
		"booking_orders": bos
	}
