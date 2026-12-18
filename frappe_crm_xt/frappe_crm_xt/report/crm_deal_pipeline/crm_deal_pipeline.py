# Copyright (c) 2025, rtCamp and contributors
# For license information, please see license.txt

import frappe
from frappe import _, qb
from frappe.query_builder.functions import Coalesce, Count, IfNull, Sum


def execute(filters=None):
	columns = get_columns()
	data = get_data(filters)
	return columns, data


def get_data(filters=None):
	"""Get CRM Deal pipeline status and value distribution"""
	Deal = qb.DocType("CRM Deal")

	query = (
		qb.from_(Deal)
		.select(
			Deal.status.as_("stage"),
			Count(Deal.name).as_("deal_count"),
			# deal value in base currency, as crm's dashboard sums it; annual_revenue is the organization's
			Sum(Coalesce(Deal.deal_value, 0) * IfNull(Deal.exchange_rate, 1)).as_("total_value"),
		)
		.groupby(Deal.status)
	)

	result = query.run(as_dict=True)

	# Calculate percentages and add metadata
	total_deals = sum(row.get("deal_count", 0) for row in result)
	total_value = sum(row.get("total_value", 0) for row in result)

	currency = frappe.db.get_single_value("FCRM Settings", "currency") or "USD"
	for row in result:
		row["currency"] = currency
		row["deal_percentage"] = (
			round((row.get("deal_count", 0) / total_deals * 100), 2) if total_deals > 0 else 0
		)
		row["value_percentage"] = (
			round((row.get("total_value", 0) / total_value * 100), 2) if total_value > 0 else 0
		)

	return result


def get_columns():
	columns = [
		{
			"label": _("Deal Stage"),
			"fieldname": "stage",
			"fieldtype": "Data",
			"width": 150,
		},
		{
			"label": _("Deal Count"),
			"fieldname": "deal_count",
			"fieldtype": "Int",
			"width": 120,
		},
		{
			"label": _("% of Deals"),
			"fieldname": "deal_percentage",
			"fieldtype": "Percent",
			"width": 120,
		},
		{
			"label": _("Total Value"),
			"fieldname": "total_value",
			"fieldtype": "Currency",
			"options": "currency",
			"width": 150,
		},
		{
			"label": _("% of Value"),
			"fieldname": "value_percentage",
			"fieldtype": "Percent",
			"width": 120,
		},
	]
	return columns
