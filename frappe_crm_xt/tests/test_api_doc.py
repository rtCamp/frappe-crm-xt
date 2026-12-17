# Copyright (c) 2025, rtCamp and contributors
# For license information, please see license.txt

from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase

from frappe_crm_xt.api.doc import get_data, get_linked_docs_of_document


class TestApiDoc(IntegrationTestCase):
	def test_unsupported_doctype_passes_rows_through(self):
		"""For doctypes that aren't CRM Lead/Deal, rows are forwarded unchanged"""
		upstream_rows = [
			{"reference_doctype": "Contact", "doc": "C1"},
			{"reference_doctype": "Other", "doc": "O1"},
		]

		with patch("crm.api.doc.get_linked_docs_of_document", return_value=upstream_rows):
			out = get_linked_docs_of_document(doctype="User", docname="Administrator")

		self.assertEqual(out, upstream_rows)

	def test_crm_deal_filters_hidden_reference_doctypes(self):
		"""For CRM Deal parent, rows whose reference_doctype is Contact/Address/Gmail Thread are dropped"""
		upstream_rows = [
			{"reference_doctype": "Contact", "doc": "C1"},
			{"reference_doctype": "Address", "doc": "A1"},
			{"reference_doctype": "Gmail Thread", "doc": "G1"},
			{"reference_doctype": "CRM Task", "doc": "T1"},
		]

		deal = frappe.get_doc({"doctype": "CRM Deal"}).insert(ignore_permissions=True)

		with patch("crm.api.doc.get_linked_docs_of_document", return_value=upstream_rows):
			out = get_linked_docs_of_document(doctype="CRM Deal", docname=deal.name)

		out_refs = {row["reference_doctype"] for row in out}
		self.assertNotIn("Contact", out_refs)
		self.assertNotIn("Address", out_refs)
		self.assertNotIn("Gmail Thread", out_refs)
		self.assertIn("CRM Task", out_refs)

	def test_crm_lead_filters_hidden_doc_values(self):
		"""For CRM Lead parent, rows whose 'doc' is Contact/Address/Gmail Thread are dropped"""
		# The override also filters on row["doc"] in the hidden set
		upstream_rows = [
			{"reference_doctype": "Something", "doc": "Contact"},
			{"reference_doctype": "Something", "doc": "Other"},
		]

		lead = frappe.get_doc(
			{"doctype": "CRM Lead", "first_name": f"XT-{frappe.generate_hash(length=6)}"}
		).insert(ignore_permissions=True)

		with patch("crm.api.doc.get_linked_docs_of_document", return_value=upstream_rows):
			out = get_linked_docs_of_document(doctype="CRM Lead", docname=lead.name)

		out_docs = [row["doc"] for row in out]
		self.assertNotIn("Contact", out_docs)
		self.assertIn("Other", out_docs)

	def test_empty_upstream_returns_empty(self):
		"""An empty upstream result yields an empty list"""
		deal = frappe.get_doc({"doctype": "CRM Deal"}).insert(ignore_permissions=True)

		with patch("crm.api.doc.get_linked_docs_of_document", return_value=None):
			out = get_linked_docs_of_document(doctype="CRM Deal", docname=deal.name)

		self.assertEqual(out, [])


class TestContactListData(IntegrationTestCase):
	@staticmethod
	def make_contact(first_name, links=()):
		return (
			frappe.get_doc({"doctype": "Contact", "first_name": first_name, "links": list(links)})
			.insert(ignore_permissions=True)
			.name
		)

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		org = frappe.get_doc({"doctype": "CRM Organization", "organization_name": "Xt Contact List Org"})
		org.insert(ignore_permissions=True)
		cls.org_contact = cls.make_contact(
			"Xt List Org", [{"link_doctype": "CRM Organization", "link_name": org.name}]
		)
		cls.deal_contact = cls.make_contact("Xt List Deal")
		cls.unrelated_contact = cls.make_contact("Xt List Unrelated")
		frappe.get_doc(
			{"doctype": "CRM Deal", "title": "Xt List Deal", "contacts": [{"contact": cls.deal_contact}]}
		).insert(ignore_permissions=True)
		cls.filters = {"first_name": ["like", "Xt List%"]}

	def test_contact_list_shows_only_crm_related_contacts(self):
		out = get_data(doctype="Contact", filters=self.filters, order_by="modified desc")

		self.assertEqual({row.name for row in out["data"]}, {self.org_contact, self.deal_contact})
		self.assertEqual(out["total_count"], 2)

	def test_name_filter_from_the_list_is_kept(self):
		filters = {"name": ["in", [self.deal_contact, self.unrelated_contact]]}

		out = get_data(doctype="Contact", filters=filters, order_by="modified desc")

		self.assertEqual([row.name for row in out["data"]], [self.deal_contact])

	def test_other_lists_are_not_restricted(self):
		names = frappe.get_list("Contact", filters=self.filters, pluck="name")
		self.assertIn(self.unrelated_contact, names)

		with patch("crm.api.doc.get_data", side_effect=lambda **kwargs: kwargs["filters"]):
			self.assertEqual(get_data(doctype="CRM Deal", filters={}, order_by="modified desc"), {})
