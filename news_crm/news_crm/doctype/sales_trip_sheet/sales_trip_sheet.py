# Copyright (c) 2026, Shabas Ahammed (shabaseravannur3@gmail.com) and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

class SalesTripSheet(Document):
	def validate(self):
		self.calculate_distance()
		self.calculate_km_charges()
		self.calculate_food_allowance()

	def calculate_distance(self):
		if self.starting_km and self.ending_km and self.ending_km >= self.starting_km:
			self.total_distance = self.ending_km - self.starting_km

	def calculate_km_charges(self):
		if self.total_distance and self.km_charge:
			self.total_km_charge = self.total_distance * self.km_charge

	def calculate_food_allowance(self):
		total = (self.breakfast or 0.0) + (self.lunch or 0.0) + (self.dinner or 0.0)
		self.total_food_allowance = total
