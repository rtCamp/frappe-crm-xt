"""Show the new Other Services field next to Service Type in saved Lead/Deal layouts."""

import frappe

OLD = '"custom_service_type"'
NEW = '"custom_service_type", "custom_other_services"'


def execute():
	for name, layout in frappe.get_all(
		"CRM Fields Layout",
		filters={"dt": ["in", ["CRM Lead", "CRM Deal"]], "type": "Data Fields"},
		fields=["name", "layout"],
		as_list=True,
	):
		if layout and OLD in layout and "custom_other_services" not in layout:
			frappe.db.set_value(
				"CRM Fields Layout", name, "layout", layout.replace(OLD, NEW), update_modified=False
			)
