# Copyright (c) 2026, rtCamp and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.query_builder import Case
from frappe.query_builder.functions import Avg, Count, Max, Min, Round, Sum
from frappe.utils import add_days, getdate


def execute(filters=None):
	columns = get_columns()
	data = get_data(filters=filters)
	return columns, data


def get_data(filters=None):
	today = getdate()
	weekday = today.weekday()

	last_monday = add_days(today, -(weekday + 7))
	last_sunday = add_days(today, -(weekday + 1))

	deal = frappe.qb.DocType("CRM Deal")
	sla_met = Case().when(deal.sla_status == "Fulfilled", 1).else_(0)

	return (
		frappe.qb.from_(deal)
		.select(
			deal.deal_owner.as_("sales_person"),
			Avg(deal.first_response_time).as_("avg_first_response"),
			Round(Sum(sla_met) * 100.0 / Count(deal.name), 2).as_("sla_met"),
			Min(deal.first_response_time).as_("fastest_response"),
			Max(deal.first_response_time).as_("slowest_response"),
		)
		.where(deal.modified.between(last_monday, last_sunday))
		.groupby(deal.deal_owner)
		.run(as_dict=True)
	)


def get_columns():
	columns = [
		{
			"label": _("Sales Person"),
			"fieldname": "sales_person",
			"fieldtype": "Link",
			"options": "User",
			"width": 200,
		},
		{
			"label": _("Avg First Response"),
			"fieldname": "avg_first_response",
			"fieldtype": "Duration",
			"width": 200,
		},
		{
			"label": _("SLA Met %"),
			"fieldname": "sla_met",
			"fieldtype": "Percent",
			"width": 200,
		},
		{
			"label": _("Fastest Response"),
			"fieldname": "fastest_response",
			"fieldtype": "Duration",
			"width": 200,
		},
		{
			"label": _("Slowest Response"),
			"fieldname": "slowest_response",
			"fieldtype": "Duration",
		},
	]
	return columns
