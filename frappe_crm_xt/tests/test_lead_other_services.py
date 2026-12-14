import frappe
from crm.fcrm.doctype.crm_lead.crm_lead import convert_to_deal
from frappe.tests import IntegrationTestCase


class TestLeadOtherServices(IntegrationTestCase):
	def test_convert_copies_other_services(self):
		"""Stock lead -> deal conversion copies custom_other_services by matching fieldname."""
		services = [
			frappe.get_doc({"doctype": "Service Type", "title": f"XT-Svc-{frappe.generate_hash(length=6)}"})
			.insert(ignore_permissions=True)
			.name
			for _ in range(2)
		]
		lead = frappe.get_doc(
			{
				"doctype": "CRM Lead",
				"first_name": "XT-OtherServices",
				"custom_other_services": [{"service_type": s} for s in services],
			}
		).insert(ignore_permissions=True)

		deal = frappe.get_doc("CRM Deal", convert_to_deal(lead.name))
		lead.reload()

		self.assertEqual([r.service_type for r in deal.custom_other_services], services)
		self.assertEqual([r.service_type for r in lead.custom_other_services], services)
