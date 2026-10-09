import frappe
from frappe import _
from frappe.model.document import Document

class AdPropertyStandardRateMaster(Document):
	def validate(self):
		if self.property:
			prop = frappe.db.get_value("Ad Property Master", self.property, ["media_type", "calculation_method", "description", "reference_image"], as_dict=True)
			if prop:
				if not self.delivery_media_type:
					self.delivery_media_type = prop.media_type
				if not self.calculation_method:
					self.calculation_method = prop.calculation_method
				if not self.media_type:
					self.media_type = prop.media_type
				if not self.description and prop.get("description"):
					self.description = prop.description
				if not self.reference_image and prop.get("reference_image"):
					self.reference_image = prop.reference_image

		is_tv = self.media_type in ["TV", "Television"]
		is_event = self.media_type == "Event"
		is_digital = self.media_type == "Digital"

		if is_tv:
			if self.calculation_method == "Seconds":
				has_slots = bool(self.get("time_slots"))
				if not has_slots and (not self.start_time or not self.end_time):
					frappe.throw(_("For TV standard rates with Seconds calculation, please provide Time Slot rows with Start Time, End Time, and Rate."))

				if has_slots:
					for idx, slot in enumerate(self.get("time_slots")):
						if not slot.start_time or not slot.end_time:
							frappe.throw(_("Row #{0}: Start Time and End Time are required.").format(idx + 1))
						if not slot.standard_rate or float(slot.standard_rate) <= 0:
							frappe.throw(_("Row #{0}: Standard Rate must be greater than 0.").format(idx + 1))

					if not self.standard_rate or float(self.standard_rate) == 0:
						self.standard_rate = self.time_slots[0].standard_rate
					if not self.start_time:
						self.start_time = self.time_slots[0].start_time
					if not self.end_time:
						self.end_time = self.time_slots[0].end_time

				self.program = None
				self.program_rates = []
				self.event = None
				self.platform = None
				self.digital_category = None
			else:
				has_prog_rates = bool(self.get("program_rates"))
				if not self.program and not has_prog_rates:
					frappe.throw(_("Program or Program-Wise Rates table is required for TV standard rates with {0} calculation.").format(self.calculation_method))

				if has_prog_rates:
					for idx, pr in enumerate(self.get("program_rates")):
						if not pr.program:
							frappe.throw(_("Row #{0}: TV Program is required.").format(idx + 1))
						if not pr.standard_rate or float(pr.standard_rate) <= 0:
							frappe.throw(_("Row #{0}: Standard Rate must be greater than 0.").format(idx + 1))
					if not self.standard_rate or float(self.standard_rate) == 0:
						self.standard_rate = self.program_rates[0].standard_rate
					if not self.program:
						self.program = self.program_rates[0].program
				else:
					if not self.standard_rate or float(self.standard_rate) <= 0:
						frappe.throw(_("Standard Rate is required."))

				self.start_time = None
				self.end_time = None
				self.time_slots = []
				self.event = None
				self.platform = None
				self.digital_category = None

		elif is_event:
			if not self.event:
				frappe.throw(_("Event is required for Event standard rates."))
			if not self.standard_rate or float(self.standard_rate) <= 0:
				frappe.throw(_("Standard Rate is required."))
			self.start_time = None
			self.end_time = None
			self.time_slots = []
			self.program = None
			self.platform = None
			self.digital_category = None

		elif is_digital:
			if not self.platform:
				frappe.throw(_("Digital Platform is required for Digital standard rates."))
			if not self.digital_category:
				frappe.throw(_("Digital Category is required for Digital standard rates."))
			if not self.standard_rate or float(self.standard_rate) <= 0:
				frappe.throw(_("Standard Rate is required."))
			self.start_time = None
			self.end_time = None
			self.time_slots = []
			self.program = None
			self.event = None


def time_to_seconds(val):
	"""Converts time string, timedelta, or datetime.time to integer seconds since midnight."""
	if not val:
		return None
	if isinstance(val, str):
		parts = val.strip().split(":")
		h = int(parts[0]) if len(parts) > 0 and parts[0] else 0
		m = int(parts[1]) if len(parts) > 1 and parts[1] else 0
		s = int(parts[2]) if len(parts) > 2 and parts[2] else 0
		return h * 3600 + m * 60 + s
	if hasattr(val, "total_seconds"):
		return int(val.total_seconds())
	if hasattr(val, "hour"):
		return val.hour * 3600 + val.minute * 60 + val.second
	return None


def match_time_slot(slots, user_start_time, user_end_time=None):
	"""Matches a given start_time and optional end_time against a list of time slot dicts/docs."""
	if not slots:
		return None

	user_start_sec = time_to_seconds(user_start_time)
	user_end_sec = time_to_seconds(user_end_time)

	# 1. Exact start and end time match
	if user_start_sec is not None and user_end_sec is not None:
		for s in slots:
			s_start = time_to_seconds(s.get("start_time"))
			s_end = time_to_seconds(s.get("end_time"))
			if user_start_sec == s_start and user_end_sec == s_end:
				return s

	# 2. Start time falls within slot [slot_start, slot_end)
	if user_start_sec is not None:
		for s in slots:
			s_start = time_to_seconds(s.get("start_time"))
			s_end = time_to_seconds(s.get("end_time"))
			if s_start is not None and s_end is not None:
				if s_start < s_end:
					if s_start <= user_start_sec < s_end:
						return s
				else:
					# Crosses midnight (e.g. 23:00 to 06:00)
					if user_start_sec >= s_start or user_start_sec < s_end:
						return s

	# 3. Fallback: return first slot
	return slots[0] if slots else None


@frappe.whitelist()
def get_property_rate_details(property_name, media_type, program=None, start_time=None, end_time=None, event=None, platform=None, digital_category=None):
	"""Returns standard rate, calculation method, matched slot name, and all available time slots."""
	if not property_name:
		return {"standard_rate": 0.0, "calculation_method": "Quantity", "matched_slot_name": "", "time_slots": []}

	calc_method = frappe.db.get_value("Ad Property Master", property_name, "calculation_method") or "Quantity"
	is_tv = media_type in ["TV", "Television"]
	media_filter = ["in", ["TV", "Television"]] if is_tv else media_type

	time_slots = []
	matched_slot_name = ""

	if is_tv and calc_method == "Seconds":
		rate_docs = frappe.get_all(
			"Ad Property Standard Rate Master",
			filters={"property": property_name, "media_type": media_filter, "status": "Active"},
			fields=["name", "standard_rate"],
			order_by="creation desc"
		)
		for rdoc in rate_docs:
			raw_slots = frappe.get_all(
				"Ad Property Time Slot Rate",
				filters={"parent": rdoc.name},
				fields=["slot_name", "start_time", "end_time", "standard_rate"],
				order_by="idx asc"
			)
			if raw_slots:
				time_slots = raw_slots
				break

		if time_slots and (start_time or end_time):
			matched = match_time_slot(time_slots, start_time, end_time)
			if matched:
				rate = float(matched.get("standard_rate") or 0.0)
				matched_slot_name = matched.get("slot_name") or f"{matched.get('start_time')} - {matched.get('end_time')}"
				return {
					"standard_rate": rate,
					"calculation_method": calc_method,
					"matched_slot_name": matched_slot_name,
					"time_slots": time_slots
				}
		elif time_slots:
			first = time_slots[0]
			matched_slot_name = first.get("slot_name") or f"{first.get('start_time')} - {first.get('end_time')}"
			return {
				"standard_rate": float(first.get("standard_rate") or 0.0),
				"calculation_method": calc_method,
				"matched_slot_name": matched_slot_name,
				"time_slots": time_slots
			}

	rate = get_property_rate(
		property_name=property_name,
		media_type=media_type,
		program=program,
		start_time=start_time,
		end_time=end_time,
		event=event,
		platform=platform,
		digital_category=digital_category
	)
	return {
		"standard_rate": rate,
		"calculation_method": calc_method,
		"matched_slot_name": matched_slot_name,
		"time_slots": time_slots
	}


@frappe.whitelist()
def get_property_rate(property_name, media_type, program=None, start_time=None, end_time=None, event=None, platform=None, digital_category=None):
	"""Returns the standard rate for a property in a given media type considering media specific conditions."""
	if not property_name or not media_type:
		return 0.0

	is_tv = media_type in ["TV", "Television"]
	media_filter = ["in", ["TV", "Television"]] if is_tv else media_type

	# 1. Condition-specific match
	if is_tv:
		calc_method = frappe.db.get_value("Ad Property Master", property_name, "calculation_method")
		if calc_method == "Seconds":
			# First check child table time_slots
			rate_docs = frappe.get_all(
				"Ad Property Standard Rate Master",
				filters={"property": property_name, "media_type": media_filter, "status": "Active"},
				fields=["name", "standard_rate"],
				order_by="creation desc"
			)
			for rdoc in rate_docs:
				slots = frappe.get_all(
					"Ad Property Time Slot Rate",
					filters={"parent": rdoc.name},
					fields=["slot_name", "start_time", "end_time", "standard_rate"],
					order_by="idx asc"
				)
				if slots:
					if start_time or end_time:
						matched = match_time_slot(slots, start_time, end_time)
						if matched:
							return float(matched.get("standard_rate") or 0.0)
					return float(slots[0].get("standard_rate") or rdoc.standard_rate or 0.0)

			# If no child table, check parent document start_time/end_time match
			if start_time and end_time:
				rate = frappe.db.get_value(
					"Ad Property Standard Rate Master",
					{
						"property": property_name,
						"media_type": media_filter,
						"start_time": start_time,
						"end_time": end_time,
						"status": "Active"
					},
					"standard_rate"
				)
				if rate is not None:
					return float(rate)

		elif calc_method != "Seconds" and program:
			# 1. Check Ad Property Program Rate child table across active masters
			prog_row = frappe.db.sql("""
				SELECT pr.standard_rate
				FROM `tabAd Property Program Rate` pr
				JOIN `tabAd Property Standard Rate Master` rm ON pr.parent = rm.name
				WHERE rm.property = %s AND rm.status = 'Active' AND pr.program = %s
				ORDER BY rm.creation DESC LIMIT 1
			""", (property_name, program), as_dict=True)
			if prog_row and prog_row[0].standard_rate:
				return float(prog_row[0].standard_rate)

			# 2. Check parent document program field
			rate = frappe.db.get_value(
				"Ad Property Standard Rate Master",
				{
					"property": property_name,
					"media_type": media_filter,
					"program": program,
					"status": "Active"
				},
				"standard_rate"
			)
			if rate is not None:
				return float(rate)

	elif media_type == "Event" and event:
		rate = frappe.db.get_value(
			"Ad Property Standard Rate Master",
			{
				"property": property_name,
				"media_type": media_filter,
				"event": event,
				"status": "Active"
			},
			"standard_rate"
		)
		if rate is not None:
			return float(rate)

	elif media_type == "Digital":
		if platform and digital_category:
			rate = frappe.db.get_value(
				"Ad Property Standard Rate Master",
				{
					"property": property_name,
					"media_type": media_filter,
					"platform": platform,
					"digital_category": digital_category,
					"status": "Active"
				},
				"standard_rate"
			)
			if rate is not None:
				return float(rate)
		if platform:
			rate = frappe.db.get_value(
				"Ad Property Standard Rate Master",
				{
					"property": property_name,
					"media_type": media_filter,
					"platform": platform,
					"status": "Active"
				},
				"standard_rate"
			)
			if rate is not None:
				return float(rate)

	# 2. General match by property and media type in Ad Property Standard Rate Master
	rate = frappe.db.get_value(
		"Ad Property Standard Rate Master",
		{
			"property": property_name,
			"media_type": media_filter,
			"status": "Active"
		},
		"standard_rate"
	)
	if rate is not None:
		return float(rate)

	# 3. Check if there's a rate for the property's primary delivery media type
	delivery_media_type = frappe.db.get_value("Ad Property Master", property_name, "media_type")
	if delivery_media_type and delivery_media_type != media_type:
		fallback_rate = frappe.db.get_value(
			"Ad Property Standard Rate Master",
			{
				"property": property_name,
				"media_type": delivery_media_type,
				"status": "Active"
			},
			"standard_rate"
		)
		if fallback_rate is not None:
			return float(fallback_rate)

	# 4. Fallback to Ad Property Master.standard_rate if present
	legacy_rate = frappe.db.get_value("Ad Property Master", property_name, "standard_rate")
	if legacy_rate is not None:
		return float(legacy_rate)

	return 0.0
