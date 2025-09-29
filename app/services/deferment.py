from __future__ import annotations

from datetime import date

from .. import db
from ..models import Order


def rollover_deferred_orders(to_date: date) -> int:
    """Move previously deferred orders to the new day as pending.

    Returns number of orders rolled over.
    """
    # Any order with status deferred and scheduled_date < to_date will be moved to to_date and set to pending
    q = Order.query.filter(Order.status == "deferred", Order.scheduled_date < to_date)
    count = 0
    for o in q.all():
        o.scheduled_date = to_date
        o.status = "pending"
        o.assigned_agent_id = None
        count += 1
    if count:
        db.session.commit()
    return count


