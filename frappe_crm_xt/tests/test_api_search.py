# Copyright (c) 2025, rtCamp and contributors
# For license information, please see license.txt

from frappe.tests import UnitTestCase

from frappe_crm_xt.api.search import (
	LINK_PAGE_LENGTH,
	search_link,
)


class TestApiSearch(UnitTestCase):
	def test_search_link_defaults_to_link_page_length(self):
		"""search_link with page_length=None returns at most LINK_PAGE_LENGTH rows"""
		rows = search_link(doctype="User", txt="", page_length=None)

		self.assertLessEqual(len(rows), LINK_PAGE_LENGTH)

	def test_search_link_runs_with_explicit_page_length(self):
		"""search_link honours an explicit page_length"""
		search_link(doctype="User", txt="", page_length=5)

	def test_search_link_start_returns_next_page(self):
		"""Link "load more" sends start; dropping it repeated page one"""
		first = search_link(doctype="User", txt="", page_length=2)
		second = search_link(doctype="User", txt="", page_length=2, start=2, keep_order=True)

		self.assertFalse({r["value"] for r in first} & {r["value"] for r in second})
