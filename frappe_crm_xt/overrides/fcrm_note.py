import frappe


class FCRMNoteDealPipeline:
	@property
	def deal_pipeline(self):
		if self.reference_doctype == "CRM Deal" and self.reference_docname:
			return frappe.db.get_value("CRM Deal", self.reference_docname, "custom_pipeline") or ""
		return ""
