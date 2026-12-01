from frappe import _


def get_data():
	return {
		"fieldname": "name",
		"non_standard_fieldnames": {
			"Opportunity": "name",
			"Customer": "name",
			"Marketing Client": "name",
			"Marketing Agency": "name",
		},
		"internal_links": {
			"Opportunity": "opportunity",
			"Customer": "client",
			"Marketing Client": "client",
			"Marketing Agency": "agency",
		},
		"transactions": [
			{
				"label": _("Related CRM Records"),
				"items": ["Opportunity"],
			}
		],
	}
