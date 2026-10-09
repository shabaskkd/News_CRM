frappe.ui.form.on('Ad Property Master', {
	refresh: function(frm) {
		render_preview(frm);
	},
	reference_image: function(frm) {
		render_preview(frm);
	},
	logo_position: function(frm) {
		let pos = frm.doc.logo_position;
		if (pos === 'Top Right') {
			frm.set_value('logo_top', '2%');
			frm.set_value('logo_right', '4%');
			frm.set_value('logo_bottom', 'auto');
			frm.set_value('logo_left', 'auto');
			frm.set_value('logo_width', '12%');
		} else if (pos === 'Top Left') {
			frm.set_value('logo_top', '2%');
			frm.set_value('logo_left', '4%');
			frm.set_value('logo_bottom', 'auto');
			frm.set_value('logo_right', 'auto');
			frm.set_value('logo_width', '12%');
		} else if (pos === 'Bottom Right') {
			frm.set_value('logo_bottom', '3%');
			frm.set_value('logo_right', '4%');
			frm.set_value('logo_top', 'auto');
			frm.set_value('logo_left', 'auto');
			frm.set_value('logo_width', '12%');
		} else if (pos === 'Bottom Left') {
			frm.set_value('logo_bottom', '3%');
			frm.set_value('logo_left', '4%');
			frm.set_value('logo_top', 'auto');
			frm.set_value('logo_right', 'auto');
			frm.set_value('logo_width', '12%');
		} else if (pos === 'Bottom Center' || pos === 'Bottom Center (L-Band/Ticker)') {
			frm.set_value('logo_bottom', '1%');
			frm.set_value('logo_left', '15%');
			frm.set_value('logo_right', '15%');
			frm.set_value('logo_top', 'auto');
			frm.set_value('logo_width', '70%');
		} else if (pos === 'Center') {
			frm.set_value('logo_top', '40%');
			frm.set_value('logo_left', '35%');
			frm.set_value('logo_bottom', 'auto');
			frm.set_value('logo_right', 'auto');
			frm.set_value('logo_width', '30%');
		}
		render_preview(frm);
	},
	logo_width: function(frm) { render_preview(frm); },
	logo_height: function(frm) { render_preview(frm); },
	logo_top: function(frm) { render_preview(frm); },
	logo_right: function(frm) { render_preview(frm); },
	logo_bottom: function(frm) { render_preview(frm); },
	logo_left: function(frm) { render_preview(frm); },
	logo_rotate: function(frm) { render_preview(frm); }
});

function render_preview(frm) {
	let ref_img = frm.doc.reference_image || '/files/mediaone_tv_broadcast_clean_frame.png';
	let pos_style = [];
	if (frm.doc.logo_top && frm.doc.logo_top !== 'auto') pos_style.push(`top: ${frm.doc.logo_top}`);
	if (frm.doc.logo_right && frm.doc.logo_right !== 'auto') pos_style.push(`right: ${frm.doc.logo_right}`);
	if (frm.doc.logo_bottom && frm.doc.logo_bottom !== 'auto') pos_style.push(`bottom: ${frm.doc.logo_bottom}`);
	if (frm.doc.logo_left && frm.doc.logo_left !== 'auto') pos_style.push(`left: ${frm.doc.logo_left}`);
	if (frm.doc.logo_width && frm.doc.logo_width !== 'auto') pos_style.push(`width: ${frm.doc.logo_width}`);
	if (frm.doc.logo_height && frm.doc.logo_height !== 'auto') pos_style.push(`height: ${frm.doc.logo_height}`);
	if (frm.doc.logo_rotate && frm.doc.logo_rotate !== '0deg') pos_style.push(`transform: rotate(${frm.doc.logo_rotate})`);

	let html = `
		<div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 15px; margin-top: 10px;">
			<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
				<h6 style="margin: 0; color: #1e293b; font-weight: 600;">📺 Live Visual Placement Mockup</h6>
				<span class="badge badge-info" style="font-size: 11px;">Position: ${frm.doc.logo_position || 'Top Right'}</span>
			</div>
			<div style="position: relative; max-width: 680px; margin: 0 auto; border-radius: 6px; overflow: hidden; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1), 0 2px 4px -1px rgba(0,0,0,0.06); border: 2px solid #0f172a;">
				<img src="${ref_img}" style="width: 100%; height: auto; display: block;" onerror="this.src='/files/mediaone_tv_broadcast_clean_frame.png'" />
				<div style="position: absolute; ${pos_style.join('; ')}; border: 2px dashed #10b981; background: rgba(16, 185, 129, 0.25); display: flex; align-items: center; justify-content: center; text-align: center; border-radius: 4px; box-sizing: border-box; backdrop-filter: blur(1px); min-height: 28px; z-index: 10;">
					<span style="font-size: 11px; font-weight: 700; color: #ffffff; background: #047857; padding: 2px 6px; border-radius: 3px; text-shadow: 0 1px 2px rgba(0,0,0,0.8);">CLIENT LOGO</span>
				</div>
			</div>
			<div style="font-size: 12px; color: #64748b; margin-top: 8px; text-align: center;">
				In customer proposals, the Client/Agency logo will dynamically render in this highlighted placement zone.
			</div>
		</div>
	`;
	frm.get_field('preview_html').$wrapper.html(html);
}
