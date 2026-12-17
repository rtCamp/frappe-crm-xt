# Copyright (c) 2026, rtCamp and contributors
# For license information, please see license.txt

from unittest.mock import patch

from frappe.tests import UnitTestCase

from frappe_crm_xt.www.crm import has_meetings


class TestCrmPage(UnitTestCase):
	def test_has_meetings_needs_rtminutes(self):
		"""has_meetings is True only when rtminutes is installed"""
		with patch("frappe.get_installed_apps", return_value=["frappe", "crm"]):
			self.assertFalse(has_meetings())
		with patch("frappe.get_installed_apps", return_value=["frappe", "crm", "rtminutes"]):
			self.assertTrue(has_meetings())
