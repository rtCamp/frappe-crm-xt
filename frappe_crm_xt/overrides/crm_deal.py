import frappe

INTAKE_NOTIFICATION_SUBJECT = "[CRM Update] Project Intake Notification"


class CRMDealIntakeDedup:
	@property
	def intake_notified_recently(self):
		return bool(
			frappe.db.exists(
				"Communication",
				{
					"reference_doctype": self.doctype,
					"reference_name": self.name,
					"sent_or_received": "Sent",
					"subject": INTAKE_NOTIFICATION_SUBJECT,
					"creation": [">=", frappe.utils.add_to_date(frappe.utils.now_datetime(), days=-14)],
				},
			)
		)
