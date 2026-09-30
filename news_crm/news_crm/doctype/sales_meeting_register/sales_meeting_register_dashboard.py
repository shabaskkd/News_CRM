from frappe import _

def get_data():
	return {
		'fieldname': 'sales_meeting_register',
		'internal_links': {
			'Opportunity': [None, 'opportunity'],
			'Customer': [None, 'customer']
		},
		'transactions': [
			{
				'label': _('Related CRM Records'),
				'items': ['Opportunity', 'Customer']
			}
		]
	}
