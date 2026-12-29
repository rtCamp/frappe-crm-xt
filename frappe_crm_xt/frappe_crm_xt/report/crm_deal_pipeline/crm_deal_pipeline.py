# Copyright (c) 2025, rtCamp and contributors
# For license information, please see license.txt

import frappe
from crm.api.exchange_rate import get_exchange_rate
from frappe import _, qb
from frappe.query_builder.functions import Count, Sum

CURRENCY = "USD"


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
			Deal.currency,
			Count(Deal.name).as_("deal_count"),
			Sum(Deal.deal_value).as_("deal_value"),
		)
		.groupby(Deal.status, Deal.currency)
	)

	system_currency = frappe.db.get_single_value("FCRM Settings", "currency") or CURRENCY
	stages = {}
	for row in query.run(as_dict=True):
		stage = stages.setdefault(
			row.stage, {"stage": row.stage, "deal_count": 0, "total_value": 0, "currency": CURRENCY}
		)
		stage["deal_count"] += row.deal_count
		if row.deal_value:
			currency = row.currency or system_currency
			rate = 1 if currency == CURRENCY else get_exchange_rate(currency, CURRENCY)
			stage["total_value"] += row.deal_value * rate

	result = list(stages.values())

	# Calculate percentages and add metadata
	total_deals = sum(row.get("deal_count", 0) for row in result)
	total_value = sum(row.get("total_value", 0) for row in result)

	for row in result:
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
		{
			"label": _("Currency"),
			"fieldname": "currency",
			"fieldtype": "Link",
			"options": "Currency",
			"hidden": 1,
		},
	]
	return columns
