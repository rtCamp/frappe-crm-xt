# Copyright (c) 2025, rtCamp and contributors
# For license information, please see license.txt

import frappe
from frappe import _, qb
from frappe.query_builder.functions import Count, Round, Sum
from frappe.utils import getdate
from pypika import Case, CustomFunction

YEAR = CustomFunction("YEAR", ["date"])
MONTH = CustomFunction("MONTH", ["date"])


def execute(filters=None):
	columns = get_columns()
	data = get_data(filters)
	return columns, data


def get_fiscal_year_dates(year):
	"""Start and end date of the fiscal year, or (None, None) when ERPNext is not installed."""
	# Lazy import: only this report needs ERPNext (Fiscal Year), which is not worth adding
	# to required_apps for the whole app.
	if "erpnext" not in frappe.get_installed_apps():
		frappe.msgprint(
			_("The Fiscal Year filter can't be used without ERPNext. Showing all dates."), alert=True
		)
		return None, None
	from erpnext.accounts.utils import get_fiscal_year

	fiscal_year = get_fiscal_year(fiscal_year=year, as_dict=True)
	return fiscal_year.year_start_date, fiscal_year.year_end_date


def get_data(filters):
	start_date, end_date = get_fiscal_year_dates(filters.get("year"))
	month = int(filters.get("month", "0"))

	Deal = qb.DocType("CRM Deal")
	Lead = qb.DocType("CRM Lead")
	won = Sum(Case().when(Deal.status == "Won", 1).else_(0))

	leads_assigned = qb.from_(Lead).select(Count("*")).where(Lead.lead_owner == Deal.deal_owner)
	query = (
		qb.from_(Deal)
		.select(
			Deal.deal_owner.as_("sales_person"),
			Count(Deal.name).as_("deals_created"),
			won.as_("deals_won"),
			Round(won * 100.0 / Count(Deal.name), 2).as_("conversion_rate"),
			Deal.creation.as_("period"),
		)
		.where(Deal.deal_owner.isnotnull())
		.groupby(Deal.deal_owner, YEAR(Deal.creation), MONTH(Deal.creation))
	)
	if start_date:
		leads_assigned = leads_assigned.where(Lead.creation[start_date:end_date])
		query = query.where(Deal.creation[start_date:end_date])
	if month:
		leads_assigned = leads_assigned.where(MONTH(Lead.creation) == month)
		query = query.where(MONTH(Deal.creation) == month)

	result = query.select(leads_assigned.as_("leads_assigned")).run(as_dict=True)
	for row in result:
		row["period"] = getdate(row["period"]).strftime("%B, %Y")

	return result


def get_columns():
	columns = [
		{
			"label": _("Sales Person"),
			"fieldname": "sales_person",
			"fieldtype": "Data",
			"width": 200,
		},
		{
			"label": _("Leads Assigned"),
			"fieldname": "leads_assigned",
			"fieldtype": "Float",
			"width": 200,
		},
		{
			"label": _("Deals Created"),
			"fieldname": "deals_created",
			"fieldtype": "Float",
			"width": 200,
		},
		{
			"label": _("Deals Won"),
			"fieldname": "deals_won",
			"fieldtype": "Float",
			"width": 200,
		},
		{
			"label": _("Conversion Rate"),
			"fieldname": "conversion_rate",
			"fieldtype": "Percent",
			"width": 200,
		},
		{"label": _("Period"), "fieldname": "period", "fieldtype": "Data", "width": 200},
	]
	return columns
