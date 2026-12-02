// Copyright (c) 2026, Shabas Ahammed (shabaseravannur3@gmail.com) and contributors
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
    onload: function(frm) {
        frm.set_df_property('company', 'read_only', 1);
        frm.set_df_property('company', 'reqd', 1);
        frm.set_df_property('status', 'read_only', 1);
        frm.set_df_property('office_unit', 'read_only', 0);
        frm.set_df_property('branch', 'read_only', 0);
        frm.set_df_property('region', 'read_only', 0);
        frm.set_df_property('utm_analytics_section', 'hidden', 1);
        if (frm.is_new() && (!frm.doc.status || frm.doc.status === 'Open')) {
            frm.set_value('status', 'Cold');
        }
        if (frm.is_new() && !frm.doc.party_type) {
            frm.set_value('party_type', 'Client');
        }
        if (frm.is_new() && !frm.doc.company) {
            frappe.call({
                method: 'news_crm.news_crm.customer_validation.get_user_employee_company',
                callback: function(r) {
                    if (r && r.message && !frm.doc.company) {
                        frm.set_value('company', r.message);
                    }
                }
            });
        }
        if (frm.is_new() && !frm.doc.executive) {
            frappe.call({
                method: 'news_crm.news_crm.doctype.executive.executive.get_current_user_executive',
                callback: function(r) {
                    if (r && r.message && !frm.doc.executive) {
                        frm.set_value('executive', r.message);
                        frm.trigger('executive');
                    }
                }
            });
        } else if (frm.doc.executive && (!frm.doc.region || !frm.doc.office_unit || !frm.doc.branch)) {
            frm.trigger('executive');
        }
    },
    refresh: function(frm) {
        setup_reopen_button(frm);

        // Clear standard Create action buttons
        setTimeout(() => {
            frm.remove_custom_button('Supplier Quotation', 'Create');
            frm.remove_custom_button('Request For Quotation', 'Create');
            frm.remove_custom_button('Release Order', 'Create');
            frm.remove_custom_button('Task', 'Create');
            frm.remove_custom_button('Event', 'Create');
            setup_reopen_button(frm);
        }, 300);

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
            'dashboard_tab',
            'utm_analytics_section',
            'utm_source',
            'utm_medium',
            'utm_campaign',
            'utm_content'
        ];

        fields_to_hide.forEach(f => {
            frm.set_df_property(f, 'hidden', 1);
        });

        // Ensure company is visible and strictly read-only
        frm.set_df_property('company', 'hidden', 0);
        frm.set_df_property('company', 'read_only', 1);
        frm.set_df_property('company', 'reqd', 1);
        frm.set_df_property('utm_analytics_section', 'hidden', 1);

        // Setup custom Activity tab and Dashboard connections (Open Meeting, Open Proposal, Open RO)
        if (!frm.is_new()) {
            render_opportunity_stream(frm);
            setup_activity_tab_buttons(frm);
            customize_dashboard_badges(frm);

            // Re-apply on tab switches or dynamic dashboard renders (namespaced to avoid duplicate bindings)
            frm.page.wrapper.find('.form-tab, .nav-link, .nav-item').off('click.news_crm').on('click.news_crm', function() {
                setTimeout(() => {
                    render_opportunity_stream(frm);
                    setup_activity_tab_buttons(frm);
                    customize_dashboard_badges(frm);
                }, 250);
            });
        }
    },
    executive: function(frm) {
        if (frm.doc.executive) {
            frappe.db.get_value('Executive', frm.doc.executive, ['office_unit', 'branch', 'region', 'employee']).then(r => {
                if (r && r.message) {
                    if (r.message.office_unit) frm.set_value('office_unit', r.message.office_unit);
                    if (r.message.branch) frm.set_value('branch', r.message.branch);
                    if (r.message.region) frm.set_value('region', r.message.region);
                    if (r.message.employee && !frm.doc.company) {
                        frappe.db.get_value('Employee', r.message.employee, 'company').then(cr => {
                            if (cr && cr.message && cr.message.company && !frm.doc.company) {
                                frm.set_value('company', cr.message.company);
                            }
                        });
                    }
                }
            });
        } else {
            frm.set_value('office_unit', '');
            frm.set_value('branch', '');
            frm.set_value('region', '');
        }
    },
    office_unit: function(frm) {
        if (frm.doc.office_unit) {
            frappe.db.get_value('Office Unit', frm.doc.office_unit, ['branch', 'region']).then(r => {
                if (r && r.message) {
                    if (r.message.branch) frm.set_value('branch', r.message.branch);
                    if (r.message.region) frm.set_value('region', r.message.region);
                }
            });
        }
    },
    branch: function(frm) {
        if (frm.doc.branch) {
            frappe.db.get_value('Branch', frm.doc.branch, 'region').then(r => {
                if (r && r.message && r.message.region) {
                    frm.set_value('region', r.message.region);
                }
            });
        }
    },
    status: function(frm) {
        setup_reopen_button(frm);
    },
    customer: function(frm) {
        // If customer is manually set, sync party_name
        if (frm.doc.customer) {
            frm.set_value('opportunity_from', 'Customer');
            frm.set_value('party_name', frm.doc.customer);
            frm.set_value('customer_name', frm.doc.customer);
        }
    },
    party_type: function(frm) {
        if (frm.doc.party_type === 'Client') {
            frm.set_value('marketing_agency', '');
            if (frm.doc.marketing_client) {
                frm.trigger('marketing_client');
            }
        } else if (frm.doc.party_type === 'Agency') {
            frm.set_value('marketing_client', '');
            if (frm.doc.marketing_agency) {
                frm.trigger('marketing_agency');
            }
        }
    },
    marketing_client: function(frm) {
        if (frm.doc.party_type === 'Client' && frm.doc.marketing_client) {
            // Point opportunity_from and party_name directly to Marketing Client so ERPNext onload succeeds
            // without calling get_party_details for Customer!
            frm.set_value('opportunity_from', 'Marketing Client');
            frm.set_value('party_name', frm.doc.marketing_client);
            frm.set_value('customer_name', frm.doc.marketing_client);
            frm.set_value('title', frm.doc.marketing_client);
        }
    },
    marketing_agency: function(frm) {
        if (frm.doc.party_type === 'Agency' && frm.doc.marketing_agency) {
            // Point opportunity_from and party_name directly to Marketing Agency so ERPNext onload succeeds
            // without calling get_party_details for Customer!
            frm.set_value('opportunity_from', 'Marketing Agency');
            frm.set_value('party_name', frm.doc.marketing_agency);
            frm.set_value('customer_name', frm.doc.marketing_agency);
            frm.set_value('title', frm.doc.marketing_agency);
        }
    },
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
                            <button class="btn btn-xs btn-info btn-new-bo" type="button">+ Create BO</button>
                        </div>
                    </div>

                    <!-- 4-COLUMN EQUAL GRID LAYOUT (25% / 25% / 25% / 25%) -->
                    <div class="row" style="margin-left: 0; margin-right: 0;">
                        <!-- COLUMN 1 (25%): Meetings & Activities -->
                        <div class="col-md-3 px-2 mb-3">
                            <div class="p-3 border rounded bg-white shadow-xs" style="min-height: 260px;">
                                <div class="d-flex justify-content-between align-items-center mb-2 pb-2 border-bottom">
                                    <span class="font-weight-bold text-primary" style="font-size: 13.5px;">
                                        <i class="fa fa-calendar-check-o mr-1"></i> Meetings (${(data.activities || []).length})
                                    </span>
                                    <button class="btn btn-xs btn-primary btn-new-meeting" type="button">+ Meeting</button>
                                </div>
                                ${(data.activities || []).length > 0 ? `
                                    <div class="list-group list-group-flush">
                                        ${data.activities.map(a => {
                                            const esc = frappe.utils.escape_html;
                                            return `
                                            <div class="list-group-item px-0 py-2" style="font-size: 12px; border-bottom: 1px solid #f0f4f8;">
                                                <div class="d-flex justify-content-between align-items-center">
                                                    <a href="/app/sales-meeting-register/${encodeURIComponent(a.name)}" class="font-weight-bold text-primary">${esc(a.name)}</a>
                                                    <span class="badge badge-info" style="font-size: 10px;">${esc(a.activity_type || 'Meeting')}</span>
                                                </div>
                                                <div class="small text-muted mt-1">
                                                    <i class="fa fa-clock-o mr-1"></i>${esc(a.activity_datetime || '-')} | <i class="fa fa-user mr-1"></i>${esc(a.executive || '-')}
                                                </div>
                                                <div class="d-flex justify-content-between align-items-center mt-1 flex-wrap" style="gap: 4px;">
                                                    <span class="badge badge-secondary" style="font-size: 10px;">${esc(a.outcome || '-')}</span>
                                                    ${a.next_follow_up_date ? `
                                                        <span class="badge badge-light border text-primary font-weight-bold" style="font-size: 10px;">
                                                            <i class="fa fa-calendar mr-1"></i>Next: ${esc(a.next_follow_up_date)}
                                                        </span>
                                                    ` : ''}
                                                    ${a.departure_location || a.total_distance ? `
                                                        <span class="badge badge-warning" style="font-size: 10px;">
                                                            <i class="fa fa-car mr-1"></i>Trip
                                                        </span>
                                                    ` : ''}
                                                </div>
                                            </div>
                                        `;}).join('')}
                                    </div>
                                ` : '<div class="text-muted p-4 text-center small">No meetings logged yet.</div>'}
                            </div>
                        </div>

                        <!-- COLUMN 2 (25%): Proposals -->
                        <div class="col-md-3 px-2 mb-3">
                            <div class="p-3 border rounded bg-white shadow-xs" style="min-height: 260px;">
                                <div class="d-flex justify-content-between align-items-center mb-2 pb-2 border-bottom">
                                    <span class="font-weight-bold text-success" style="font-size: 13.5px;">
                                        <i class="fa fa-file-text-o mr-1"></i> Proposals (${(data.proposals || []).length})
                                    </span>
                                    <button class="btn btn-xs btn-success btn-new-proposal" type="button">+ Proposal</button>
                                </div>
                                ${(data.proposals || []).length > 0 ? `
                                    <div class="list-group list-group-flush">
                                        ${data.proposals.map(p => {
                                            const esc = frappe.utils.escape_html;
                                            return `
                                            <div class="list-group-item px-0 py-2 d-flex justify-content-between align-items-center" style="font-size: 12px; border-bottom: 1px solid #f0f4f8;">
                                                <div>
                                                    <a href="/app/ad-proposal/${encodeURIComponent(p.name)}" class="font-weight-bold text-success">${esc(p.name)}</a>
                                                    <span class="small text-muted ml-1">(${esc(p.proposal_version)})</span>
                                                    <div class="small text-muted mt-1">Date: ${esc(p.proposal_date || '-')} | <strong>₹${format_currency(p.final_amount)}</strong></div>
                                                </div>
                                                <span class="badge badge-success p-1" style="font-size: 10px;">${esc(p.proposal_status)}</span>
                                            </div>
                                        `;}).join('')}
                                    </div>
                                ` : '<div class="text-muted small p-4 text-center">No proposals created yet.</div>'}
                            </div>
                        </div>

                        <!-- COLUMN 3 (25%): Release Orders -->
                        <div class="col-md-3 px-2 mb-3">
                            <div class="p-3 border rounded bg-white shadow-xs" style="min-height: 260px;">
                                <div class="d-flex justify-content-between align-items-center mb-2 pb-2 border-bottom">
                                    <span class="font-weight-bold text-warning" style="font-size: 13.5px;">
                                        <i class="fa fa-check-square-o mr-1"></i> Release Orders (${(data.release_orders || []).length})
                                    </span>
                                    <button class="btn btn-xs btn-warning btn-new-ro" type="button">+ Entry RO</button>
                                </div>
                                ${(data.release_orders || []).length > 0 ? `
                                    <div class="list-group list-group-flush">
                                        ${data.release_orders.map(r => {
                                            const esc = frappe.utils.escape_html;
                                            return `
                                            <div class="list-group-item px-0 py-2 d-flex justify-content-between align-items-center" style="font-size: 12px; border-bottom: 1px solid #f0f4f8;">
                                                <div>
                                                    <a href="/app/ad-release-order/${encodeURIComponent(r.name)}" class="font-weight-bold text-warning">RO: ${esc(r.ro_number)}</a>
                                                    <div class="small text-muted mt-1">Date: ${esc(r.ro_date || '-')} | <strong>₹${format_currency(r.total_ro_amount)}</strong></div>
                                                </div>
                                                <span class="badge badge-dark p-1" style="font-size: 10px;">${esc(r.ro_status)}</span>
                                            </div>
                                        `;}).join('')}
                                    </div>
                                ` : '<div class="text-muted small p-4 text-center">No Release Orders logged yet.</div>'}
                            </div>
                        </div>

                        <!-- COLUMN 4 (25%): Booking Orders (BO) -->
                        <div class="col-md-3 px-2 mb-3">
                            <div class="p-3 border rounded bg-white shadow-xs" style="min-height: 260px;">
                                <div class="d-flex justify-content-between align-items-center mb-2 pb-2 border-bottom">
                                    <span class="font-weight-bold text-info" style="font-size: 13.5px;">
                                        <i class="fa fa-shopping-cart mr-1"></i> Booking Orders (${(data.booking_orders || []).length})
                                    </span>
                                    <button class="btn btn-xs btn-info btn-new-bo" type="button">+ Create BO</button>
                                </div>
                                ${(data.booking_orders || []).length > 0 ? `
                                    <div class="list-group list-group-flush">
                                        ${data.booking_orders.map(b => {
                                            const esc = frappe.utils.escape_html;
                                            return `
                                            <div class="list-group-item px-0 py-2 d-flex justify-content-between align-items-center" style="font-size: 12px; border-bottom: 1px solid #f0f4f8;">
                                                <div>
                                                    <a href="/app/ad-booking-order/${encodeURIComponent(b.name)}" class="font-weight-bold text-info">${esc(b.name)}</a>
                                                    ${b.release_order ? `<div class="small text-muted">RO: ${esc(b.release_order)}</div>` : ''}
                                                    <div class="small text-muted mt-1">Date: ${esc(b.bo_date || '-')} | <strong>₹${format_currency(b.total_bo_amount)}</strong></div>
                                                </div>
                                                <span class="badge badge-info p-1" style="font-size: 10px;">${esc(b.bo_status || 'Draft')}</span>
                                            </div>
                                        `;}).join('')}
                                    </div>
                                ` : '<div class="text-muted small p-4 text-center">No Booking Orders created yet.</div>'}
                            </div>
                        </div>
                    </div>
                </div>
            `;

            container.append(html);

            // Bind Action Buttons
            container.find('.btn-new-meeting').on('click', function(e) {
                e.preventDefault();
                let platforms_copy = (frm.doc.platform || []).map(p => ({ platform: p.platform }));
                frappe.new_doc('Sales Meeting Register', {
                    opportunity: frm.doc.name,
                    party_type: frm.doc.party_type || 'Client',
                    client: frm.doc.marketing_client,
                    agency: frm.doc.marketing_agency,
                    customer: frm.doc.customer || '',
                    executive: frm.doc.executive,
                    platform: platforms_copy,
                    activity_type: 'Call'
                });
            });

            container.find('.btn-new-proposal').on('click', function(e) {
                e.preventDefault();
                let platforms_copy = (frm.doc.platform || []).map(p => ({ platform: p.platform }));
                frappe.new_doc('Ad Proposal', {
                    opportunity: frm.doc.name,
                    party_type: frm.doc.party_type || 'Client',
                    client: frm.doc.marketing_client,
                    agency: frm.doc.marketing_agency,
                    customer: frm.doc.customer || '',
                    executive: frm.doc.executive,
                    platform: platforms_copy
                });
            });

            container.find('.btn-new-ro').on('click', function(e) {
                e.preventDefault();
                let platforms_copy = (frm.doc.platform || []).map(p => ({ platform: p.platform }));
                frappe.new_doc('Ad Release Order', {
                    opportunity: frm.doc.name,
                    party_type: frm.doc.party_type || 'Client',
                    client: frm.doc.marketing_client,
                    agency: frm.doc.marketing_agency,
                    customer: frm.doc.customer || '',
                    executive: frm.doc.executive,
                    platform: platforms_copy
                });
            });

            container.find('.btn-new-bo').on('click', function(e) {
                e.preventDefault();
                let platforms_copy = (frm.doc.platform || []).map(p => ({ platform: p.platform }));
                frappe.new_doc('Ad Booking Order', {
                    opportunity: frm.doc.name,
                    party_type: frm.doc.party_type || 'Client',
                    client: frm.doc.marketing_client,
                    agency: frm.doc.marketing_agency,
                    customer: frm.doc.customer || '',
                    executive: frm.doc.executive,
                    platform: platforms_copy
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
            <button class="btn btn-xs btn-info btn-act-bo" type="button" style="padding: 3px 8px;">
                <i class="fa fa-shopping-cart mr-1"></i> Booking Order
            </button>
        </div>
    `);

    btn_html.find('.btn-act-meeting').on('click', function(e) {
        e.preventDefault();
        e.stopPropagation();
        let platforms_copy = (frm.doc.platform || []).map(p => ({ platform: p.platform }));
        frappe.new_doc('Sales Meeting Register', {
            opportunity: frm.doc.name,
            party_type: frm.doc.party_type || 'Client',
            client: frm.doc.marketing_client,
            agency: frm.doc.marketing_agency,
            customer: frm.doc.customer || '',
            executive: frm.doc.executive,
            office_unit: frm.doc.office_unit,
            branch: frm.doc.branch,
            region: frm.doc.region,
            platform: platforms_copy,
            activity_type: 'Offline Meeting'
        });
    });

    btn_html.find('.btn-act-proposal').on('click', function(e) {
        e.preventDefault();
        e.stopPropagation();
        let platforms_copy = (frm.doc.platform || []).map(p => ({ platform: p.platform }));
        frappe.new_doc('Ad Proposal', {
            opportunity: frm.doc.name,
            party_type: frm.doc.party_type || 'Client',
            client: frm.doc.marketing_client,
            agency: frm.doc.marketing_agency,
            customer: frm.doc.customer || '',
            executive: frm.doc.executive,
            office_unit: frm.doc.office_unit,
            branch: frm.doc.branch,
            region: frm.doc.region,
            platform: platforms_copy
        });
    });

    btn_html.find('.btn-act-ro').on('click', function(e) {
        e.preventDefault();
        e.stopPropagation();
        let platforms_copy = (frm.doc.platform || []).map(p => ({ platform: p.platform }));
        frappe.new_doc('Ad Release Order', {
            opportunity: frm.doc.name,
            party_type: frm.doc.party_type || 'Client',
            client: frm.doc.marketing_client,
            agency: frm.doc.marketing_agency,
            customer: frm.doc.customer || '',
            executive: frm.doc.executive,
            office_unit: frm.doc.office_unit,
            branch: frm.doc.branch,
            region: frm.doc.region,
            platform: platforms_copy
        });
    });

    btn_html.find('.btn-act-bo').on('click', function(e) {
        e.preventDefault();
        e.stopPropagation();
        let platforms_copy = (frm.doc.platform || []).map(p => ({ platform: p.platform }));
        frappe.new_doc('Ad Booking Order', {
            opportunity: frm.doc.name,
            party_type: frm.doc.party_type || 'Client',
            client: frm.doc.marketing_client,
            agency: frm.doc.marketing_agency,
            customer: frm.doc.customer || '',
            executive: frm.doc.executive,
            office_unit: frm.doc.office_unit,
            branch: frm.doc.branch,
            region: frm.doc.region,
            platform: platforms_copy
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

    // Relabel connections to Open Meeting, Open Proposal, Open RO, Open BO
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

    let bo_link = wrapper.find('.document-link[data-doctype="Ad Booking Order"]');
    if (bo_link.length) {
        bo_link.find('.document-link-name, .badge-link-name, span').first().text('Open BO');
    }
}

function setup_reopen_button(frm) {
    if (!frm) return;

    // Always clear standard Close and Reopen buttons first
    frm.remove_custom_button(__('Close'));
    frm.remove_custom_button('Close');
    frm.remove_custom_button(__('Reopen'));
    frm.remove_custom_button('Reopen');

    if (frm.is_new() || !frm.doc.name) {
        return;
    }

    let s = (frm.doc.status || "").toLowerCase();
    let is_lost = s === "closed lost" || s === "customer not interested" || s.includes("lost") || s.includes("not interested");

    if (!is_lost) {
        return;
    }

    // Only show Reopen button when status is Lost AFTER a Meeting
    frappe.db.get_list('Sales Meeting Register', {
        filters: { opportunity: frm.doc.name, docstatus: ['<', 2] },
        fields: ['name'],
        limit: 1
    }).then(meetings => {
        let cur_s = (frm.doc.status || "").toLowerCase();
        let cur_lost = cur_s === "closed lost" || cur_s === "customer not interested" || cur_s.includes("lost") || cur_s.includes("not interested");
        if (cur_lost && meetings && meetings.length > 0) {
            frm.remove_custom_button(__('Reopen'));
            frm.remove_custom_button('Reopen');
            frm.add_custom_button(__('Reopen'), function() {
                frappe.confirm(__('Are you sure you want to reopen this Opportunity?'), function() {
                    frm.set_value('lost_reasons', []);
                    frm.set_value('order_lost_reason', '');
                    frm.set_value('status', 'Cold');
                    frm.save().then(() => {
                        frappe.show_alert({ message: __('Opportunity Reopened to Cold stage'), indicator: 'green' });
                    });
                });
            }).addClass('btn-primary');
        } else {
            frm.remove_custom_button(__('Reopen'));
            frm.remove_custom_button('Reopen');
        }
    });
}
