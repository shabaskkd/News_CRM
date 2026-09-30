from frappe import _

def get_data(data=None):
	return {
		'fieldname': 'opportunity',
		'non_standard_fieldnames': {
			'Sales Meeting Register': 'opportunity',
			'Ad Proposal': 'opportunity',
			'Ad Release Order': 'opportunity'
		},
		'transactions': [
			{
				'label': _('CRM Actions'),
				'items': ['Sales Meeting Register', 'Ad Proposal', 'Ad Release Order']
			}
		]
	}
