frappe.pages['opportunity-workspace'].on_page_load = function(wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'Opportunity 360 Workspace',
		single_column: true
	});

	frappe.opportunity_workspace = new OpportunityWorkspace(page);
};

class OpportunityWorkspace {
	constructor(page) {
		this.page = page;
		this.setup_field();
	}

	setup_field() {
		let me = this;
		this.opp_field = this.page.add_field({
			fieldname: 'opportunity',
			label: __('Select Opportunity'),
			fieldtype: 'Link',
			options: 'Opportunity',
			change: function() {
				me.load_data(this.get_value());
			}
		});
	}

	load_data(opportunity_name) {
		if (!opportunity_name) return;
		const me = this;

		frappe.call({
			method: 'news_crm.news_crm.opportunity_summary.get_opportunity_summary',
			args: { opportunity: opportunity_name },
			callback: function(r) {
				if (r.message) {
					me.render_workspace(r.message);
				}
			}
		});
	}

	render_workspace(data) {
		let opp = data.opportunity;
		const esc = (v) => frappe.utils.escape_html(v == null ? '' : String(v));
		let body = $(this.page.body);
		body.find('.opp-workspace-container').remove();

		let html = `
			<div class="opp-workspace-container" style="padding: 15px;">
				<!-- Header Card -->
				<div class="card p-3 mb-3 shadow-sm border-0" style="background: #f8f9fa; border-radius: 8px;">
					<div class="d-flex justify-content-between align-items-center mb-2">
						<div>
							<h3 class="m-0 font-weight-bold text-primary">${esc(opp.campaign_name)}</h3>
							<small class="text-muted">Customer: <strong>${esc(opp.customer)}</strong> | Media Type: <strong>${esc(opp.media_type)}</strong></small>
						</div>
						<div>
							<span class="badge badge-info p-2 mr-2">${esc(opp.stage)}</span>
							<span class="badge badge-warning p-2">${esc(opp.temperature)}</span>
						</div>
					</div>
					<div class="row text-center mt-3">
						<div class="col-md-3"><strong>Agency:</strong> ${esc(opp.agency || 'Direct')}</div>
						<div class="col-md-3"><strong>Executive:</strong> ${esc(opp.executive)}</div>
						<div class="col-md-3"><strong>Expected Value:</strong> ₹${format_currency(opp.expected_value || 0)}</div>
						<div class="col-md-3"><strong>Probability:</strong> ${esc(opp.probability || 0)}%</div>
					</div>
				</div>

				<!-- Top Action Buttons -->
				<div class="mb-3 d-flex flex-wrap gap-2">
					<button class="btn btn-sm btn-primary btn-act" data-act="meeting">+ Create Sales Meeting</button>
					<button class="btn btn-sm btn-success btn-act" data-act="proposal">+ Create Proposal</button>
					<button class="btn btn-sm btn-warning btn-act" data-act="ro">+ Create Release Order</button>
				</div>

				<!-- Primary 3 Sections -->
				<ul class="nav nav-tabs nav-fill font-weight-bold" id="oppMainTabs" role="tablist" style="font-size: 1.1rem;">
					<li class="nav-item">
						<a class="nav-link active py-3" id="t-meetings" data-toggle="tab" href="#tab-meetings" role="tab">
							<i class="fa fa-calendar-check-o mr-2"></i>1. Meetings & Activities (${(data.activities || []).length})
						</a>
					</li>
					<li class="nav-item">
						<a class="nav-link py-3" id="t-proposals" data-toggle="tab" href="#tab-proposals" role="tab">
							<i class="fa fa-file-text-o mr-2"></i>2. Proposals (${(data.proposals || []).length})
						</a>
					</li>
					<li class="nav-item">
						<a class="nav-link py-3" id="t-ro" data-toggle="tab" href="#tab-ro" role="tab">
							<i class="fa fa-check-square-o mr-2"></i>3. Release Orders (${(data.release_orders || []).length})
						</a>
					</li>
				</ul>

				<div class="tab-content p-4 border border-top-0 bg-white shadow-sm" id="oppTabsContent" style="min-height: 350px; border-radius: 0 0 8px 8px;">
					<!-- Section 1: Meetings & Activities -->
					<div class="tab-pane fade show active" id="tab-meetings" role="tabpanel">
						<div class="d-flex justify-content-between align-items-center mb-3">
							<h5 class="m-0 text-primary font-weight-bold">Section 1: Meetings & Activities</h5>
							<button class="btn btn-sm btn-outline-primary btn-act" data-act="meeting">+ Log Meeting</button>
						</div>
						<ul class="list-group">
							${(data.activities || []).map(a => `
								<li class="list-group-item d-flex justify-content-between align-items-center">
									<div>
										<span class="badge badge-info p-2 mr-2">${esc(a.activity_type || 'Meeting')}</span>
										<strong>${esc(a.name)}</strong> | Date: ${esc(a.activity_datetime)} | Outcome: <strong>${esc(a.outcome || '-')}</strong>
										${a.notes ? `<div class="small text-muted mt-1">${esc(a.notes)}</div>` : ''}
									</div>
									<div>
										<span class="text-muted small">Executive: ${esc(a.executive)}</span>
									</div>
								</li>
							`).join('') || '<li class="list-group-item text-muted text-center py-4">No meetings or activities logged yet.</li>'}
						</ul>
					</div>

					<!-- Section 2: Proposals -->
					<div class="tab-pane fade" id="tab-proposals" role="tabpanel">
						<div class="d-flex justify-content-between align-items-center mb-3">
							<h5 class="m-0 text-success font-weight-bold">Section 2: Proposals</h5>
							<button class="btn btn-sm btn-outline-success btn-act" data-act="proposal">+ Create Proposal</button>
						</div>
						<ul class="list-group">
							${(data.proposals || []).map(p => `
								<li class="list-group-item d-flex justify-content-between align-items-center">
									<div>
										<span class="badge badge-secondary p-2 mr-2">${esc(p.proposal_version)}</span>
										<strong>${esc(p.name)}</strong> | Date: ${esc(p.proposal_date)} | Amount: <strong>₹${format_currency(p.final_amount)}</strong>
									</div>
									<div>
										<span class="badge badge-success p-2">${esc(p.proposal_status)}</span>
									</div>
								</li>
							`).join('') || '<li class="list-group-item text-muted text-center py-4">No proposals created yet.</li>'}
						</ul>
					</div>

					<!-- Section 3: Release Orders -->
					<div class="tab-pane fade" id="tab-ro" role="tabpanel">
						<div class="d-flex justify-content-between align-items-center mb-3">
							<h5 class="m-0 text-warning font-weight-bold">Section 3: Release Orders (RO)</h5>
							<button class="btn btn-sm btn-outline-warning btn-act" data-act="ro">+ Entry Release Order</button>
						</div>
						<ul class="list-group">
							${(data.release_orders || []).map(r => `
								<li class="list-group-item d-flex justify-content-between align-items-center">
									<div>
										<span class="badge badge-dark p-2 mr-2">RO Ref: ${esc(r.ro_number)}</span>
										<strong>${esc(r.name)}</strong> | Date: ${esc(r.ro_date)} | Amount: <strong>₹${format_currency(r.total_ro_amount)}</strong>
									</div>
									<div>
										<span class="badge badge-info p-2">${esc(r.ro_status)}</span>
									</div>
								</li>
							`).join('') || '<li class="list-group-item text-muted text-center py-4">No Release Orders received yet.</li>'}
						</ul>
					</div>
				</div>
			</div>
		`;

		body.append(html);

		// Handle quick action buttons
		body.find('.btn-act').on('click', function() {
			let act = $(this).attr('data-act');
			if (act === 'meeting') {
				frappe.new_doc('Sales Meeting Register', { opportunity: opp.name, customer: opp.customer, executive: opp.executive, activity_type: 'Call' });
			} else if (act === 'proposal') {
				frappe.new_doc('Ad Proposal', { opportunity: opp.name, customer: opp.customer, executive: opp.executive });
			} else if (act === 'ro') {
				frappe.new_doc('Ad Release Order', { opportunity: opp.name, customer: opp.customer, executive: opp.executive });
			}
		});
	}
}
