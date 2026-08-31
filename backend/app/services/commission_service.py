from typing import Dict, Any, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from backend.app.models.partner import BrokerPartner, CommissionRecord
from backend.app.models.finance import Booking

class CommissionCalculationService:
    """
    Tiered Real-Estate Commission Engine:
    - Silver Tier: 2.0% Base
    - Gold Tier: 2.5% (>= 5 bookings/yr)
    - Platinum Tier: 3.0% (>= 15 bookings/yr)
    - Diamond Tier: 3.5% (>= 30 bookings/yr)
    - Standard TDS deduction: 5.0%
    """
    TIER_RATES = {
        "SILVER": 2.0,
        "GOLD": 2.5,
        "PLATINUM": 3.0,
        "DIAMOND": 3.5
    }

    @staticmethod
    def calculate_and_create_broker_commission(
        db: Session,
        booking: Booking,
        broker: BrokerPartner,
        approved_by_user_id: Optional[str] = None
    ) -> CommissionRecord:
        deal_value = booking.grand_total_price or booking.net_taxable_amount
        tier_rate = CommissionCalculationService.TIER_RATES.get(broker.tier, broker.commission_percentage or 2.0)
        
        gross_commission = round(deal_value * (tier_rate / 100.0), 2)
        tds_percentage = 5.0
        tds_amount = round(gross_commission * (tds_percentage / 100.0), 2)
        net_payable = round(gross_commission - tds_amount, 2)

        record_num = f"COM-{int(datetime.now(timezone.utc).timestamp())}"

        comm_record = CommissionRecord(
            tenant_id=booking.tenant_id,
            record_number=record_num,
            booking_id=booking.id,
            beneficiary_type="BROKER",
            beneficiary_id=broker.id,
            beneficiary_name=broker.company_name or broker.contact_person,
            deal_value=deal_value,
            commission_rate_percentage=tier_rate,
            total_commission_amount=gross_commission,
            tds_deduction_percentage=tds_percentage,
            tds_amount=tds_amount,
            net_payable_amount=net_payable,
            paid_amount=0.0,
            pending_amount=net_payable,
            status="APPROVED",
            approved_by_user_id=approved_by_user_id,
            notes=f"Commission generated for Booking {booking.booking_number} ({tier_rate}% Tier: {broker.tier})"
        )
        db.add(comm_record)

        # Update partner totals
        broker.total_bookings_closed = (broker.total_bookings_closed or 0) + 1
        broker.total_commission_earned = round((broker.total_commission_earned or 0.0) + net_payable, 2)
        
        db.commit()
        db.refresh(comm_record)
        return comm_record
