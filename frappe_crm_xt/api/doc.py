"""Override of `crm.api.doc.get_linked_docs_of_document`.

Hides Contact / Address / Gmail Thread from the linked-docs modal when
the parent is a CRM Lead or CRM Deal. Upstream's unlink flow doesn't
work for these doctypes (writes the wrong field name), so showing them
in the modal just gives users a broken "Unlink" button.

We don't lose any cleanup — the matching `ignore_links_on_delete` hook
plus the `on_trash` handler in `doc_events.lead_deal_delete` strip the
back-references automatically when the parent is deleted. Users never
have to manually unlink these.
"""

from __future__ import annotations

import frappe

_HIDDEN_FROM_MODAL = frozenset({"Contact", "Address", "Gmail Thread"})
_SUPPORTED_TARGET_DOCTYPES = frozenset({"CRM Lead", "CRM Deal"})


@frappe.whitelist()
def get_linked_docs_of_document(doctype: str, docname: str):
	from crm.api.doc import get_linked_docs_of_document as upstream

	rows = upstream(doctype=doctype, docname=docname) or []
	if doctype not in _SUPPORTED_TARGET_DOCTYPES:
		return rows

	return [
		row
		for row in rows
		if row.get("reference_doctype") not in _HIDDEN_FROM_MODAL and row.get("doc") not in _HIDDEN_FROM_MODAL
	]


_CRM_CONTACT_LINK_DOCTYPES = ("CRM Lead", "CRM Deal", "CRM Organization", "Customer")


@frappe.whitelist()
def get_data(doctype: str, filters: dict, **kwargs):
	"""Run upstream `crm.api.doc.get_data`, limiting the Contact list to CRM-related contacts."""
	from crm.api.doc import get_data as upstream

	if doctype == "Contact":
		# Upstream merges default_filters last, where a filter on name would replace the restriction.
		filters = {**filters, **(frappe.parse_json(kwargs.pop("default_filters", None)) or {})}
		filters["name"] = ["in", crm_contact_names(filters)]
	# The request also carries arguments upstream does not take (such as `cmd`); drop those.
	return upstream(doctype=doctype, filters=filters, **frappe.get_newargs(upstream, kwargs))


@frappe.whitelist()
def export_query():
	"""Run Frappe's list export, limiting a Contact export from the CRM UI to CRM-related contacts."""
	from urllib.parse import urlparse

	from frappe.desk import reportview

	form = frappe.form_dict
	# The CRM UI and the desk share this endpoint; only the page the request came from tells them apart.
	referer_path = urlparse(frappe.get_request_header("Referer") or "").path
	if form.get("doctype") == "Contact" and referer_path.startswith("/crm"):
		filters = frappe.parse_json(form.get("filters")) or {}
		if isinstance(filters, dict):
			filters = {**filters, "name": ["in", crm_contact_names(filters)]}
		else:
			filters = [*filters, ["Contact", "name", "in", crm_contact_names({})]]
		form.filters = frappe.as_json(filters)
	return reportview.export_query()


def crm_contact_names(filters: dict) -> list[str]:
	"""Names of contacts linked to a CRM Lead, CRM Deal, CRM Organization or Customer.

	A contact with a company name also counts: that is all the CRM UI stores when an
	organization is picked or typed on a contact.
	"""
	DynamicLink = frappe.qb.DocType("Dynamic Link")
	Contact = frappe.qb.DocType("Contact")
	DealContact = frappe.qb.DocType("CRM Contacts")
	Deal = frappe.qb.DocType("CRM Deal")

	# Resolved to a list first: list filters cannot take a subquery, and a correlated
	# lookup per contact row takes minutes on ~190k contacts.
	query = (
		frappe.qb.from_(DynamicLink)
		.select(DynamicLink.parent)
		.where(
			(DynamicLink.parenttype == "Contact") & DynamicLink.link_doctype.isin(_CRM_CONTACT_LINK_DOCTYPES)
		)
		.union(
			frappe.qb.from_(DealContact)
			.select(DealContact.contact)
			.where(DealContact.parenttype == "CRM Deal")
		)
		.union(frappe.qb.from_(Deal).select(Deal.contact))
		.union(frappe.qb.from_(Deal).select(Deal.custom_vip_contact))
		.union(
			frappe.qb.from_(Contact)
			.select(Contact.name)
			.where(Contact.company_name.isnotnull() & (Contact.company_name != ""))
		)
	)
	# ERPNext is optional, so the Customer table may not exist.
	if frappe.db.table_exists("Customer"):
		Customer = frappe.qb.DocType("Customer")
		query = query.union(frappe.qb.from_(Customer).select(Customer.customer_primary_contact))
	names = [name for name in query.run(pluck=True) if name]
	if "name" not in filters:
		return names

	# The list's own filter on name shares the "name" key, so apply it here.
	name_filter = filters["name"]
	operator, value = name_filter if isinstance(name_filter, list | tuple) else ("=", name_filter)
	return frappe.get_all("Contact", filters=[["name", "in", names], ["name", operator, value]], pluck="name")
