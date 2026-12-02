app_name = "news_crm"
app_title = "News CRM"
app_publisher = "Shabas Ahammed"
app_description = "News CRM for Media and Broadcast Industry"
app_email = "shabaseravannur3@gmail.com"
app_license = "mit"
required_apps = ["frappe/erpnext"]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/news_crm/css/news_crm.css"
# app_include_js = "/assets/news_crm/js/news_crm.js"

# DocType JS
# ----------
doctype_js = {
	"Opportunity": "public/js/opportunity.js"
}

doctype_list_js = {
	"Opportunity": "public/js/opportunity_list.js"
}

# Document Events
# ---------------
doc_events = {
	"Opportunity": {
		"before_validate": [
			"news_crm.news_crm.customer_validation.validate_opportunity"
		]
	},
	"Customer": {
		"validate": [
			"news_crm.news_crm.customer_validation.validate_customer"
		]
	},
	"Sales Invoice": {
		"validate": [
			"news_crm.news_crm.customer_validation.validate_sales_invoice"
		]
	}
}

# Dashboards Override
# -------------------
override_doctype_dashboards = {
	"Opportunity": "news_crm.news_crm.opportunity_dashboard.get_data"
}

# Installation Hooks
# ------------------
after_install = "news_crm.news_crm.crm_setup.setup_crm_customizations"
