from typing import Dict, Any, Optional
from backend.app.models.property import PropertyUnit, Project

class PricingEngineService:
    """
    Computes precise real estate cost sheets and quotations:
    - Base Price = Area * Base Rate
    - PLC (Preferred Location Charge) = Area * PLC Rate
    - Floor Rise Charge = Floor Number * Floor Rise Rate * Area
    - Parking & Clubhouse Charges
    - GST Tax (5% Standard Residential)
    - Estimated Stamp Duty & Registration (~6.5%)
    """
    @staticmethod
    def calculate_cost_sheet(
        unit: PropertyUnit,
        project: Project,
        discount_amount: float = 0.0,
        custom_parking_count: int = 1
    ) -> Dict[str, Any]:
        area = unit.super_builtup_area_sqft or 1500.0
        base_rate = unit.base_rate_sqft or project.base_price_sqft or 6500.0
        plc_rate = unit.plc_rate_sqft or 200.0 if (unit.is_corner_unit or unit.is_park_facing) else 0.0
        floor_rise_rate = project.floor_rise_charge_per_floor or 50.0
        
        # Calculations
        base_amount = round(area * base_rate, 2)
        plc_amount = round(area * plc_rate, 2)
        floor_rise_amount = round(unit.floor_number * floor_rise_rate * area, 2)
        
        parking_amount = round((project.car_parking_charge or 350000.0) * custom_parking_count, 2)
        clubhouse_amount = round(project.clubhouse_charge or 200000.0, 2)
        statutory_infra_amount = round(area * 150.0, 2) # ₹150/sq.ft for BESCOM/BWSSB/Infra

        # Gross taxable
        subtotal_before_discount = (
            base_amount + plc_amount + floor_rise_amount +
            parking_amount + clubhouse_amount + statutory_infra_amount
        )
        
        net_taxable_amount = max(0.0, subtotal_before_discount - discount_amount)
        
        # GST (5%)
        gst_percentage = project.gst_percentage or 5.0
        gst_amount = round(net_taxable_amount * (gst_percentage / 100.0), 2)
        
        # Agreement Cost
        agreement_cost = round(net_taxable_amount + gst_amount, 2)
        
        # Stamp duty & registration estimate (approx 6.5% of agreement cost)
        stamp_duty_percentage = 6.5
        stamp_duty_estimate = round(agreement_cost * (stamp_duty_percentage / 100.0), 2)
        
        # Grand Total
        grand_total = round(agreement_cost + stamp_duty_estimate, 2)
        
        # Token / Booking Amount (Typically 10% or fixed 5 Lakhs)
        booking_token_amount = min(500000.0, round(agreement_cost * 0.05, 2))

        return {
            "unit_number": unit.unit_number,
            "project_name": project.name,
            "unit_type": unit.unit_type,
            "super_builtup_area_sqft": area,
            "carpet_area_sqft": unit.carpet_area_sqft,
            "base_rate_sqft": base_rate,
            "base_amount": base_amount,
            "plc_rate_sqft": plc_rate,
            "plc_amount": plc_amount,
            "floor_number": unit.floor_number,
            "floor_rise_amount": floor_rise_amount,
            "parking_charges": parking_amount,
            "clubhouse_charges": clubhouse_amount,
            "statutory_infra_charges": statutory_infra_amount,
            "discount_amount": discount_amount,
            "net_taxable_amount": net_taxable_amount,
            "gst_percentage": gst_percentage,
            "gst_amount": gst_amount,
            "agreement_cost": agreement_cost,
            "stamp_duty_percentage": stamp_duty_percentage,
            "stamp_duty_estimate": stamp_duty_estimate,
            "grand_total": grand_total,
            "booking_token_amount": booking_token_amount
        }
