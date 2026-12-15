import frappe

INTAKE_NOTIFICATION_SUBJECT = "[CRM Update] Project Intake Notification"


class CRMDealIntakeDedup:
	"""Mixin exposing a recent-intake-email check to Notification conditions.

	Lets the Delivery-team Project Intake Notification de-duplicate without a DB
	call in its condition, which Frappe v16.65+ no longer allows. This getter
	runs as normal app code, so the Communication lookup is fine here.

	Mixed in via `extend_doctype_class` so it stacks with other apps' overrides.
	"""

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
