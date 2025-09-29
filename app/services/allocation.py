from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import date
from math import radians, sin, cos, sqrt, atan2
from typing import Iterable, List

from .. import db
from ..models import Warehouse, Agent, AgentCheckin, Order, Assignment


KM_PER_MINUTE = 1.0 / 5.0  # 1 km = 5 minutes => 0.2 km per min
MINUTES_PER_DAY_CAP = 600  # 10 hours
KM_PER_DAY_CAP = 100.0


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat/2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon/2) ** 2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))
    return R * c


def minutes_for_distance(distance_km: float) -> int:
    return int(round(distance_km / KM_PER_MINUTE))


def _rate_for_orders(count: int) -> int:
    if count >= 50:
        return 42
    if count >= 25:
        return 35
    return 25  # assumption for <25


def run_allocation_for_date(target_date: date) -> None:
    # Pull checked-in agents and pending orders for the date
    checkins = AgentCheckin.query.filter_by(date=target_date).all()
    agent_ids = [c.agent_id for c in checkins]
    agents = Agent.query.filter(Agent.id.in_(agent_ids)).all()
    if not agents:
        return

    pending_orders = Order.query.filter_by(scheduled_date=target_date, status="pending").all()
    # Group by warehouse
    agents_by_wh = defaultdict(list)
    for a in agents:
        agents_by_wh[a.warehouse_id].append(a)
    orders_by_wh = defaultdict(list)
    for o in pending_orders:
        orders_by_wh[o.warehouse_id].append(o)

    for wh_id, wh_orders in orders_by_wh.items():
        wh_agents = agents_by_wh.get(wh_id, [])
        if not wh_agents:
            continue
        warehouse = Warehouse.query.get(wh_id)
        _allocate_warehouse_day(warehouse, wh_agents, wh_orders, target_date)

    db.session.commit()


def _allocate_warehouse_day(warehouse: Warehouse, agents: List[Agent], orders: List[Order], target_date: date) -> None:
    # Fair distribution: round-robin starting points for agents
    # Build per-agent route using nearest-feasible selection until caps hit
    unassigned = set(o.id for o in orders)
    orders_map = {o.id: o for o in orders}

    # Track per-agent stats
    per_agent_orders: dict[int, list[int]] = {a.id: [] for a in agents}
    per_agent_km: dict[int, float] = {a.id: 0.0 for a in agents}
    per_agent_minutes: dict[int, int] = {a.id: 0 for a in agents}

    # Precompute for speed
    def dist_from(lat1, lon1, order_obj: Order) -> float:
        return haversine_km(lat1, lon1, order_obj.latitude, order_obj.longitude)

    agent_queue = deque(agents)
    while unassigned and agent_queue:
        agent = agent_queue.popleft()

        current_lat = warehouse.latitude
        current_lon = warehouse.longitude
        assigned_any = False

        # Continue adding nearest feasible orders for this agent until caps are hit
        while True:
            # Choose nearest feasible order by distance from current position
            best_order_id = None
            best_dist = None
            # Compute remaining caps taking into account return-to-warehouse reservation later
            for oid in list(unassigned):
                o = orders_map[oid]
                to_order_km = dist_from(current_lat, current_lon, o)
                back_home_km = haversine_km(o.latitude, o.longitude, warehouse.latitude, warehouse.longitude)
                # Prospective totals if we add this order now
                candidate_total_km = per_agent_km[agent.id] + to_order_km
                candidate_total_minutes = per_agent_minutes[agent.id] + minutes_for_distance(to_order_km)
                # Ensure we can still return home within caps
                candidate_total_km_with_return = candidate_total_km + back_home_km
                candidate_total_minutes_with_return = candidate_total_minutes + minutes_for_distance(back_home_km)
                if candidate_total_km_with_return > KM_PER_DAY_CAP:
                    continue
                if candidate_total_minutes_with_return > MINUTES_PER_DAY_CAP:
                    continue
                if best_dist is None or to_order_km < best_dist:
                    best_dist = to_order_km
                    best_order_id = oid

            if best_order_id is None:
                break

            # Assign the chosen order
            o = orders_map[best_order_id]
            travel_km = haversine_km(current_lat, current_lon, o.latitude, o.longitude)
            per_agent_km[agent.id] += travel_km
            per_agent_minutes[agent.id] += minutes_for_distance(travel_km)
            per_agent_orders[agent.id].append(o.id)
            unassigned.remove(o.id)
            current_lat, current_lon = o.latitude, o.longitude
            assigned_any = True

            # If agent is close to caps, try to stop to ensure safe return
            back_home_km = haversine_km(current_lat, current_lon, warehouse.latitude, warehouse.longitude)
            if per_agent_km[agent.id] + back_home_km >= KM_PER_DAY_CAP:
                break
            if per_agent_minutes[agent.id] + minutes_for_distance(back_home_km) >= MINUTES_PER_DAY_CAP:
                break

        # Add return trip
        if assigned_any:
            back_home_km = haversine_km(current_lat, current_lon, warehouse.latitude, warehouse.longitude)
            per_agent_km[agent.id] += back_home_km
            per_agent_minutes[agent.id] += minutes_for_distance(back_home_km)

        # Requeue agent if they can still take more in another round and unassigned remain
        if unassigned and (per_agent_km[agent.id] < KM_PER_DAY_CAP and per_agent_minutes[agent.id] < MINUTES_PER_DAY_CAP):
            agent_queue.append(agent)

    # Persist assignments
    for agent in agents:
        order_ids = per_agent_orders[agent.id]
        # Update orders
        for oid in order_ids:
            o = orders_map[oid]
            o.status = "assigned"
            o.assigned_agent_id = agent.id
        count = len(order_ids)
        earnings = count * _rate_for_orders(count)
        # Persist base earnings; the ₹500/day floor is enforced in costing/metrics views
        assignment = Assignment(
            date=target_date,
            agent_id=agent.id,
            warehouse_id=warehouse.id,
            orders_count=count,
            total_km=round(per_agent_km[agent.id], 2),
            total_minutes=per_agent_minutes[agent.id],
            earnings=earnings,
        )
        db.session.add(assignment)

    # Mark remaining as deferred
    for oid in unassigned:
        o = orders_map[oid]
        o.status = "deferred"
        # scheduled_date will be moved by defer logic executed externally (e.g., next day)


