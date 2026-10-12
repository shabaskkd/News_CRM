import os
import json
import frappe

def get_template_html():
    app_path = frappe.get_app_path("news_crm")
    source_file = os.path.join(
        app_path, "news_crm", "print_format",
        "combined_media_proposal_template",
        "combined_media_proposal_template.json"
    )
    with open(source_file, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get("html", "")

def sync_all():
    """
    Sync unified multi-page proposal template across all proposal print formats
    and update MariaDB database records.
    """
    frappe.flags.in_migrate = True
    html_content = get_template_html()
    if not html_content:
        raise ValueError("Template HTML content is empty in combined_media_proposal_template.json")

    templates = [
        "Combined Media Proposal Template",
        "Television Proposal Template",
        "Digital Proposal Template",
        "Event Proposal Template"
    ]

    app_path = frappe.get_app_path("news_crm")

    for t_name in templates:
        folder_name = frappe.scrub(t_name)
        file_path = os.path.join(app_path, "news_crm", "print_format", folder_name, f"{folder_name}.json")

        if os.path.exists(file_path):
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            data["html"] = html_content
            data["modified"] = str(frappe.utils.now())
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=1)
            print(f"Updated JSON file for {t_name} at {file_path}")

        # Sync in database
        if frappe.db.exists("Print Format", t_name):
            pf_doc = frappe.get_doc("Print Format", t_name)
            pf_doc.html = html_content
            pf_doc.flags.ignore_permissions = True
            pf_doc.save()
            print(f"Updated Print Format document in DB: {t_name}")
        else:
            pf_doc = frappe.get_doc({
                "doctype": "Print Format",
                "name": t_name,
                "doc_type": "Ad Proposal",
                "module": "News CRM",
                "standard": "Yes",
                "custom_format": 1,
                "print_format_type": "Jinja",
                "html": html_content
            })
            pf_doc.flags.ignore_permissions = True
            pf_doc.insert()
            print(f"Inserted new Print Format in DB: {t_name}")

    # Set default_print_format on Ad Proposal doctype
    dt_path = os.path.join(app_path, "news_crm", "doctype", "ad_proposal", "ad_proposal.json")
    if os.path.exists(dt_path):
        with open(dt_path, "r", encoding="utf-8") as f:
            dt_data = json.load(f)
        dt_data["default_print_format"] = "Combined Media Proposal Template"
        with open(dt_path, "w", encoding="utf-8") as f:
            json.dump(dt_data, f, indent=1)
        print("Updated default_print_format in ad_proposal.json")

    frappe.db.set_value("DocType", "Ad Proposal", "default_print_format", "Combined Media Proposal Template")
    frappe.db.commit()
    print("Database committed successfully.")

if __name__ == "__main__":
    sync_all()
