from __future__ import annotations

from collections import defaultdict
from datetime import date

from ..models import Assignment, Order, Warehouse


def print_metrics_for_date(target_date: date) -> None:
    assignments = Assignment.query.filter_by(date=target_date).all()
    by_wh = defaultdict(list)
    for a in assignments:
        by_wh[a.warehouse_id].append(a)

    print(f"=== Metrics for {target_date} ===")
    grand_orders = 0
    grand_km = 0.0
    grand_minutes = 0
    grand_earnings = 0
    for wh_id, items in by_wh.items():
        wh = Warehouse.query.get(wh_id)
        total_orders = sum(i.orders_count for i in items)
        total_km = sum(i.total_km for i in items)
        total_minutes = sum(i.total_minutes for i in items)
        # Enforce ₹500/day floor per agent with at least one order for costing
        total_earnings = sum(max(i.earnings, 500) if i.orders_count > 0 else 0 for i in items)
        grand_orders += total_orders
        grand_km += total_km
        grand_minutes += total_minutes
        grand_earnings += total_earnings
        print(f"Warehouse {wh.name}: orders={total_orders}, km={total_km:.1f}, min={total_minutes}, earnings=INR {total_earnings}")

    deferred = Order.query.filter_by(scheduled_date=target_date, status="deferred").count()
    print("--- Totals ---")
    print(f"Orders={grand_orders}, km={grand_km:.1f}, min={grand_minutes}, earnings=INR {grand_earnings}, deferred={deferred}")


