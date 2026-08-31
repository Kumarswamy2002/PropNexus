from typing import List, Dict, Any, Optional
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session
from backend.app.models.finance import Booking, PaymentMilestone, PaymentTransaction

class FinanceMilestoneService:
    """
    Generates standard Construction-Linked Payment (CLP) milestone schedules:
    1. On Booking Token (10%)
    2. On Agreement Signing / Allotment (10%)
    3. On Foundation Completion (15%)
    4. On Superstructure / 5th Slab Completion (15%)
    5. On Superstructure / 10th Slab Completion (15%)
    6. On Brickwork & MEP Piping (15%)
    7. On Flooring & Finishing (10%)
    8. On Handover & Possession (10%)
    """
    STANDARD_CLP_SCHEDULE = [
        {"name": "On Booking (Token)", "percentage": 10.0, "stage": "BOOKING", "days_offset": 0},
        {"name": "On Sale Agreement Signing", "percentage": 10.0, "stage": "AGREEMENT", "days_offset": 30},
        {"name": "On Foundation & Plinth Completion", "percentage": 15.0, "stage": "FOUNDATION", "days_offset": 90},
        {"name": "On Superstructure Slab 5", "percentage": 15.0, "stage": "SLAB_5", "days_offset": 180},
        {"name": "On Superstructure Slab 10", "percentage": 15.0, "stage": "SLAB_10", "days_offset": 270},
        {"name": "On Internal Brickwork & MEP Piping", "percentage": 15.0, "stage": "BRICKWORK", "days_offset": 360},
        {"name": "On Flooring & Internal Finishing", "percentage": 10.0, "stage": "FINISHING", "days_offset": 450},
        {"name": "On Handover & Possession Notice", "percentage": 10.0, "stage": "POSSESSION", "days_offset": 540},
    ]

    @staticmethod
    def generate_milestones_for_booking(db: Session, booking: Booking) -> List[PaymentMilestone]:
        total_amount = booking.grand_total_price or booking.net_taxable_amount
        milestones = []
        now = datetime.now(timezone.utc)

        for idx, item in enumerate(FinanceMilestoneService.STANDARD_CLP_SCHEDULE, start=1):
            due_amount = round(total_amount * (item["percentage"] / 100.0), 2)
            due_date = now + timedelta(days=item["days_offset"])
            
            # First milestone may already be partially/fully paid as token
            status = "PAID" if idx == 1 and booking.booking_token_amount >= due_amount else ("PARTIALLY_PAID" if idx == 1 and booking.booking_token_amount > 0 else "UPCOMING")
            paid_amount = booking.booking_token_amount if idx == 1 else 0.0

            milestone = PaymentMilestone(
                tenant_id=booking.tenant_id,
                booking_id=booking.id,
                milestone_name=item["name"],
                sequence_order=idx,
                percentage=item["percentage"],
                due_amount=due_amount,
                paid_amount=paid_amount,
                due_date=due_date,
                status=status,
                construction_event=item["stage"]
            )
            db.add(milestone)
            milestones.append(milestone)

        db.commit()
        return milestones

    @staticmethod
    def record_payment(
        db: Session,
        booking: Booking,
        amount: float,
        payment_mode: str,
        payment_reference: str,
        bank_name: str = "",
        milestone_id: Optional[str] = None,
        recorded_by_user_id: Optional[str] = None
    ) -> PaymentTransaction:
        txn_number = f"TXN-{int(datetime.now(timezone.utc).timestamp())}"
        receipt_num = f"RCP-{int(datetime.now(timezone.utc).timestamp())}"

        txn = PaymentTransaction(
            tenant_id=booking.tenant_id,
            booking_id=booking.id,
            transaction_number=txn_number,
            milestone_id=milestone_id,
            amount=amount,
            payment_mode=payment_mode,
            payment_reference=payment_reference,
            bank_name=bank_name,
            status="VERIFIED",
            receipt_number=receipt_num,
            receipt_url=f"/api/v1/finance/receipts/{receipt_num}.pdf",
            recorded_by_user_id=recorded_by_user_id
        )
        db.add(txn)

        # Update booking balances
        booking.total_amount_paid = round((booking.total_amount_paid or 0.0) + amount, 2)
        booking.outstanding_balance = max(0.0, round(booking.grand_total_price - booking.total_amount_paid, 2))
        
        # Update milestone if specified
        if milestone_id:
            milestone = db.query(PaymentMilestone).filter(PaymentMilestone.id == milestone_id).first()
            if milestone:
                milestone.paid_amount = round((milestone.paid_amount or 0.0) + amount, 2)
                if milestone.paid_amount >= milestone.due_amount:
                    milestone.status = "PAID"
                else:
                    milestone.status = "PARTIALLY_PAID"

        db.commit()
        db.refresh(txn)
        return txn
