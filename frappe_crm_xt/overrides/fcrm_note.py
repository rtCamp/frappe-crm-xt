import frappe


class FCRMNoteDealPipeline:
	"""Mixin exposing the linked deal's pipeline to Notification conditions.

	Notification conditions run in a sandbox with no DB access (Frappe v16.65+),
	so a condition can no longer look the deal up itself. Reading
	`doc.deal_pipeline` returns the value instead; this getter runs as normal app
	code and may query the DB. Empty string when there is no linked deal.

	Mixed in via `extend_doctype_class` so it stacks with other apps' overrides.
	"""

	@property
	def deal_pipeline(self):
		if self.reference_doctype == "CRM Deal" and self.reference_docname:
			return frappe.db.get_value("CRM Deal", self.reference_docname, "custom_pipeline") or ""
		return ""
