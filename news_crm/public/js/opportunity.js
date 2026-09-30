// Copyright (c) 2026, shabas and contributors
// For license information, please see license.txt

frappe.ui.form.on('Opportunity', {
    setup: function(frm) {
        const fields_to_unreq = [
            'naming_series',
            'party_name',
            'opportunity_from',
            'currency',
            'opportunity_type',
            'source',
            'opportunity_owner',
            'sales_stage',
            'opportunity_amount'
        ];
        fields_to_unreq.forEach(f => frm.set_df_property(f, 'reqd', 0));
    },
    refresh: function(frm) {
        // Clear standard Create action buttons
        setTimeout(() => {
            frm.remove_custom_button('Supplier Quotation', 'Create');
            frm.remove_custom_button('Request For Quotation', 'Create');
            frm.remove_custom_button('Release Order', 'Create');
            frm.remove_custom_button('Task', 'Create');
            frm.remove_custom_button('Event', 'Create');
        }, 500);

        const fields_to_unreq = [
            'naming_series',
            'party_name',
            'opportunity_from',
            'currency',
            'opportunity_type',
            'source',
            'opportunity_owner',
            'sales_stage',
            'opportunity_amount'
        ];
        fields_to_unreq.forEach(f => frm.set_df_property(f, 'reqd', 0));

        // List of standard fields to hide
        const fields_to_hide = [
            'naming_series',
            'opportunity_from',
            'party_name',
            'customer_name',
            'currency',
            'opportunity_amount',
            'base_opportunity_amount',
            'opportunity_type',
            'source',
            'opportunity_owner',
            'sales_stage',
            'contact_info',
            'items_section',
            'more_info',
            'organization_details_section',
            'expected_closing',
            'probability',
            'customer_group',
            'industry',
            'market_segment',
            'territory',
            'no_of_employees',
            'annual_revenue',
            'website',
            'city',
            'state',
            'country',
            'section_break_14',
            'conversion_rate',
            'company',
            'campaign',
            'transaction_date',
            'language',
            'amended_from',
            'first_response_time',
            'lost_detail_section',
            'lost_reasons',
            'order_lost_reason',
            'competitors',
            'primary_contact_section',
            'contact_person',
            'job_title',
            'contact_email',
            'contact_mobile',
            'whatsapp',
            'phone',
            'phone_ext',
            'address_contact_section',
            'address_html',
            'contact_html',
            'contact_display',
            'items',
            'section_break_32',
            'base_total',
            'total',
            'activities_tab',
            'open_activities_html',
            'all_activities_section',
            'all_activities_html',
            'notes_tab',
            'notes_html',
            'dashboard_tab'
        ];

        fields_to_hide.forEach(f => {
            frm.set_df_property(f, 'hidden', 1);
        });

        // Setup custom Activity tab and Dashboard connections (Open Meeting, Open Proposal, Open RO)
        if (!frm.is_new()) {
            render_opportunity_stream(frm);
            setup_activity_tab_buttons(frm);
            customize_dashboard_badges(frm);

            // Re-apply on tab switches or dynamic dashboard renders
            frm.page.wrapper.find('.form-tab, .nav-link, a, .nav-item').on('click', function() {
                setTimeout(() => {
                    render_opportunity_stream(frm);
                    setup_activity_tab_buttons(frm);
                    customize_dashboard_badges(frm);
                }, 250);
            });
        }
    },
    customer: function(frm) {
        if (frm.doc.customer) {
            frm.set_value('opportunity_from', 'Customer');
            frm.set_value('party_name', frm.doc.customer);
            frm.set_value('customer_name', frm.doc.customer);
        }
    }
});

function render_opportunity_stream(frm) {
    if (!frm || frm.is_new() || !frm.doc.name || !frm.fields_dict.activity_html) return;

    // Force parent form-section and form-column of activity_html to expand to 100% full width
    let html_wrapper = $(frm.fields_dict.activity_html.wrapper);
    html_wrapper.closest('.form-column').css({
        'max-width': '100%',
        'flex': '0 0 100%',
        'width': '100%'
    });
    html_wrapper.closest('.form-section').css({
        'max-width': '100%',
        'flex': '0 0 100%',
        'width': '100%'
    });
    if (frm.fields_dict.sb_activities_stream) {
        $(frm.fields_dict.sb_activities_stream.wrapper).closest('.form-section').css({
            'max-width': '100%',
            'flex': '0 0 100%',
            'width': '100%'
        });
    }

    frappe.call({
        method: 'news_crm.news_crm.opportunity_summary.get_opportunity_summary',
        args: { opportunity: frm.doc.name },
        callback: function(r) {
            if (!r.message) return;
            let data = r.message;
            let container = $(frm.fields_dict.activity_html.wrapper);
            container.empty();

            let html = `
                <div class="crm-stream-section" style="width: 100%; margin-top: 10px;">
                    <!-- Section Header -->
                    <div class="d-flex justify-content-between align-items-center mb-3 pb-2" style="border-bottom: 1px solid #d1d8dd;">
                        <span class="font-weight-bold text-muted" style="font-size: 13px; text-transform: uppercase; letter-spacing: 0.5px;">
                            <i class="fa fa-list-alt text-primary mr-1"></i> Opportunity Activity & Transaction Stream
                        </span>
                        <div class="d-flex" style="gap: 8px;">
                            <button class="btn btn-xs btn-primary btn-new-meeting" type="button">+ Log Meeting</button>
                            <button class="btn btn-xs btn-success btn-new-proposal" type="button">+ Create Proposal</button>
                            <button class="btn btn-xs btn-warning btn-new-ro" type="button">+ Entry RO</button>
                        </div>
                    </div>

                    <!-- 3-COLUMN EQUAL GRID LAYOUT (33.33% / 33.33% / 33.33%) -->
                    <div class="row" style="margin-left: 0; margin-right: 0;">
                        <!-- COLUMN 1 (33.33%): Meetings & Activities -->
                        <div class="col-md-4 px-2 mb-3">
                            <div class="p-3 border rounded bg-white shadow-xs" style="min-height: 260px;">
                                <div class="d-flex justify-content-between align-items-center mb-2 pb-2 border-bottom">
                                    <span class="font-weight-bold text-primary" style="font-size: 14px;">
                                        <i class="fa fa-calendar-check-o mr-1"></i> Meetings (${(data.activities || []).length})
                                    </span>
                                    <button class="btn btn-xs btn-primary btn-new-meeting" type="button">+ Meeting</button>
                                </div>
                                ${(data.activities || []).length > 0 ? `
                                    <div class="list-group list-group-flush">
                                        ${data.activities.map(a => `
                                            <div class="list-group-item px-0 py-2" style="font-size: 12.5px; border-bottom: 1px solid #f0f4f8;">
                                                <div class="d-flex justify-content-between align-items-center">
                                                    <a href="/app/sales-meeting-register/${a.name}" class="font-weight-bold text-primary">${a.name}</a>
                                                    <span class="badge badge-info">${a.activity_type || 'Meeting'}</span>
                                                </div>
                                                <div class="small text-muted mt-1">
                                                    <i class="fa fa-clock-o mr-1"></i>${a.activity_datetime || '-'} | <i class="fa fa-user mr-1"></i>${a.executive || '-'}
                                                </div>
                                                <div class="d-flex justify-content-between align-items-center mt-1">
                                                    <span class="badge badge-secondary">${a.outcome || '-'}</span>
                                                    ${a.departure_location || a.total_distance ? `
                                                        <span class="badge badge-warning">
                                                            <i class="fa fa-car mr-1"></i>Trip Details
                                                        </span>
                                                    ` : ''}
                                                </div>
                                            </div>
                                        `).join('')}
                                    </div>
                                ` : '<div class="text-muted p-4 text-center small">No meetings logged yet for this Opportunity.</div>'}
                            </div>
                        </div>

                        <!-- COLUMN 2 (33.33%): Proposals -->
                        <div class="col-md-4 px-2 mb-3">
                            <div class="p-3 border rounded bg-white shadow-xs" style="min-height: 260px;">
                                <div class="d-flex justify-content-between align-items-center mb-2 pb-2 border-bottom">
                                    <span class="font-weight-bold text-success" style="font-size: 14px;">
                                        <i class="fa fa-file-text-o mr-1"></i> Proposals (${(data.proposals || []).length})
                                    </span>
                                    <button class="btn btn-xs btn-success btn-new-proposal" type="button">+ Proposal</button>
                                </div>
                                ${(data.proposals || []).length > 0 ? `
                                    <div class="list-group list-group-flush">
                                        ${data.proposals.map(p => `
                                            <div class="list-group-item px-0 py-2 d-flex justify-content-between align-items-center" style="font-size: 12.5px; border-bottom: 1px solid #f0f4f8;">
                                                <div>
                                                    <a href="/app/ad-proposal/${p.name}" class="font-weight-bold text-success">${p.name}</a>
                                                    <span class="small text-muted ml-1">(${p.proposal_version})</span>
                                                    <div class="small text-muted mt-1">Date: ${p.proposal_date || '-'} | <strong>₹${format_currency(p.final_amount)}</strong></div>
                                                </div>
                                                <span class="badge badge-success p-2">${p.proposal_status}</span>
                                            </div>
                                        `).join('')}
                                    </div>
                                ` : '<div class="text-muted small p-4 text-center">No proposals created yet.</div>'}
                            </div>
                        </div>

                        <!-- COLUMN 3 (33.33%): Release Orders -->
                        <div class="col-md-4 px-2 mb-3">
                            <div class="p-3 border rounded bg-white shadow-xs" style="min-height: 260px;">
                                <div class="d-flex justify-content-between align-items-center mb-2 pb-2 border-bottom">
                                    <span class="font-weight-bold text-warning" style="font-size: 14px;">
                                        <i class="fa fa-check-square-o mr-1"></i> Release Orders (${(data.release_orders || []).length})
                                    </span>
                                    <button class="btn btn-xs btn-warning btn-new-ro" type="button">+ Entry RO</button>
                                </div>
                                ${(data.release_orders || []).length > 0 ? `
                                    <div class="list-group list-group-flush">
                                        ${data.release_orders.map(r => `
                                            <div class="list-group-item px-0 py-2 d-flex justify-content-between align-items-center" style="font-size: 12.5px; border-bottom: 1px solid #f0f4f8;">
                                                <div>
                                                    <a href="/app/ad-release-order/${r.name}" class="font-weight-bold text-warning">RO: ${r.ro_number}</a>
                                                    <div class="small text-muted mt-1">Date: ${r.ro_date || '-'} | <strong>₹${format_currency(r.total_ro_amount)}</strong></div>
                                                </div>
                                                <span class="badge badge-dark p-2">${r.ro_status}</span>
                                            </div>
                                        `).join('')}
                                    </div>
                                ` : '<div class="text-muted small p-4 text-center">No Release Orders logged yet.</div>'}
                            </div>
                        </div>
                    </div>
                </div>
            `;

            container.append(html);

            // Bind Action Buttons
            container.find('.btn-new-meeting').on('click', function(e) {
                e.preventDefault();
                frappe.new_doc('Sales Meeting Register', {
                    opportunity: frm.doc.name,
                    customer: frm.doc.customer || frm.doc.party_name,
                    executive: frm.doc.executive,
                    activity_type: 'Call'
                });
            });

            container.find('.btn-new-proposal').on('click', function(e) {
                e.preventDefault();
                frappe.new_doc('Ad Proposal', {
                    opportunity: frm.doc.name,
                    customer: frm.doc.customer || frm.doc.party_name,
                    executive: frm.doc.executive
                });
            });

            container.find('.btn-new-ro').on('click', function(e) {
                e.preventDefault();
                frappe.new_doc('Ad Release Order', {
                    opportunity: frm.doc.name,
                    customer: frm.doc.customer || frm.doc.party_name,
                    executive: frm.doc.executive
                });
            });
        }
    });
}

function setup_activity_tab_buttons(frm) {
    if (!frm || !frm.timeline) return;

    let wrapper = frm.page.wrapper;

    // 1. Remove Task and Event buttons inside Activity tab
    wrapper.find('.btn-new-task, .btn-new-event, [data-action="new-task"], [data-action="new-event"]').remove();
    wrapper.find('button:contains("Task"), button:contains("Event"), a:contains("Task"), a:contains("Event")').each(function() {
        let txt = $(this).text().trim();
        if (txt === 'New Task' || txt === 'Task' || txt === 'New Event' || txt === 'Event' || txt.includes('Task') || txt.includes('Event')) {
            $(this).remove();
        }
    });

    // 2. Prevent duplicate injection of custom buttons
    if (wrapper.find('.custom-activity-tab-buttons').length > 0) return;

    // 3. Inject Meeting, Proposal, and Release Order buttons
    let btn_html = $(`
        <div class="custom-activity-tab-buttons d-inline-flex align-items-center ml-2" style="gap: 6px;">
            <button class="btn btn-xs btn-primary btn-act-meeting" type="button" style="padding: 3px 8px;">
                <i class="fa fa-calendar-plus-o mr-1"></i> Meeting
            </button>
            <button class="btn btn-xs btn-success btn-act-proposal" type="button" style="padding: 3px 8px;">
                <i class="fa fa-file-text-o mr-1"></i> Proposal
            </button>
            <button class="btn btn-xs btn-warning btn-act-ro" type="button" style="padding: 3px 8px;">
                <i class="fa fa-check-square-o mr-1"></i> Release Order
            </button>
        </div>
    `);

    btn_html.find('.btn-act-meeting').on('click', function(e) {
        e.preventDefault();
        e.stopPropagation();
        frappe.new_doc('Sales Meeting Register', {
            opportunity: frm.doc.name,
            customer: frm.doc.customer || frm.doc.party_name,
            executive: frm.doc.executive,
            activity_type: 'Call'
        });
    });

    btn_html.find('.btn-act-proposal').on('click', function(e) {
        e.preventDefault();
        e.stopPropagation();
        frappe.new_doc('Ad Proposal', {
            opportunity: frm.doc.name,
            customer: frm.doc.customer || frm.doc.party_name,
            executive: frm.doc.executive
        });
    });

    btn_html.find('.btn-act-ro').on('click', function(e) {
        e.preventDefault();
        e.stopPropagation();
        frappe.new_doc('Ad Release Order', {
            opportunity: frm.doc.name,
            customer: frm.doc.customer || frm.doc.party_name,
            executive: frm.doc.executive
        });
    });

    let target_container = wrapper.find('.timeline-actions, .timeline-head-actions, .timeline-head, .form-timeline').first();
    if (target_container.length) {
        target_container.append(btn_html);
    }
}

function customize_dashboard_badges(frm) {
    if (!frm || !frm.dashboard) return;
    let wrapper = frm.page.wrapper;

    // Remove Task, Event, and legacy Ad Opportunity Activity badges/links
    wrapper.find('.document-link[data-doctype="Task"], .document-link[data-doctype="Event"], .document-link[data-doctype="Ad Opportunity Activity"]').remove();
    wrapper.find('.open-notification[data-doctype="Task"], .open-notification[data-doctype="Event"], .open-notification[data-doctype="Ad Opportunity Activity"]').remove();

    // Relabel connections to Open Meeting, Open Proposal, Open RO
    let act_link = wrapper.find('.document-link[data-doctype="Sales Meeting Register"]');
    if (act_link.length) {
        act_link.find('.document-link-name, .badge-link-name, span').first().text('Open Meeting');
    }

    let prop_link = wrapper.find('.document-link[data-doctype="Ad Proposal"]');
    if (prop_link.length) {
        prop_link.find('.document-link-name, .badge-link-name, span').first().text('Open Proposal');
    }

    let ro_link = wrapper.find('.document-link[data-doctype="Ad Release Order"]');
    if (ro_link.length) {
        ro_link.find('.document-link-name, .badge-link-name, span').first().text('Open RO');
    }
}
