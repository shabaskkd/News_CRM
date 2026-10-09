frappe.listview_settings['Opportunity'] = {
    add_fields: ["party_type", "marketing_client", "marketing_agency", "executive", "media_type", "status"],
    get_indicator: function(doc) {
        let s = (doc.status || "Cold").toLowerCase();
        if (s.includes("won") || s.includes("received") || s.includes("success")) {
            return [__(doc.status), "green", "status,=," + doc.status];
        } else if (s.includes("hot") || s.includes("proposal")) {
            return [__(doc.status), "orange", "status,=," + doc.status];
        } else if (s.includes("warm") || s.includes("follow") || s.includes("negotiat")) {
            return [__(doc.status), "yellow", "status,=," + doc.status];
        } else if (s.includes("cold")) {
            return [__(doc.status), "blue", "status,=," + doc.status];
        } else if (s.includes("lost") || s.includes("not interested") || s.includes("reject") || s.includes("cancel")) {
            return [__(doc.status), "red", "status,=," + doc.status];
        }
        return [__(doc.status || "Cold"), "purple", "status,=," + doc.status];
    }
};
