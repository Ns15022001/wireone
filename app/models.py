from __future__ import annotations

from datetime import date, datetime
from dataclasses import dataclass
from typing import Optional

from . import db


class Warehouse(db.Model):
    __tablename__ = "warehouses"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)


class Agent(db.Model):
    __tablename__ = "agents"
    __table_args__ = (
        db.Index("ix_agents_warehouse", "warehouse_id"),
    )

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    warehouse_id = db.Column(db.Integer, db.ForeignKey("warehouses.id"), nullable=False)
    active = db.Column(db.Boolean, default=True, nullable=False)

    warehouse = db.relationship("Warehouse")


class AgentCheckin(db.Model):
    __tablename__ = "agent_checkins"
    __table_args__ = (
        db.Index("ix_agent_checkins_agent_date", "agent_id", "date"),
        db.Index("ix_agent_checkins_date", "date"),
    )

    id = db.Column(db.Integer, primary_key=True)
    agent_id = db.Column(db.Integer, db.ForeignKey("agents.id"), nullable=False)
    date = db.Column(db.Date, nullable=False)

    agent = db.relationship("Agent")


class Order(db.Model):
    __tablename__ = "orders"
    __table_args__ = (
        db.Index("ix_orders_wh_date_status", "warehouse_id", "scheduled_date", "status"),
        db.Index("ix_orders_date_status", "scheduled_date", "status"),
    )

    id = db.Column(db.Integer, primary_key=True)
    warehouse_id = db.Column(db.Integer, db.ForeignKey("warehouses.id"), nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default="pending", nullable=False)  # pending, assigned, delivered, deferred
    scheduled_date = db.Column(db.Date, nullable=False)
    assigned_agent_id = db.Column(db.Integer, db.ForeignKey("agents.id"), nullable=True)

    warehouse = db.relationship("Warehouse")
    assigned_agent = db.relationship("Agent")


class Assignment(db.Model):
    __tablename__ = "assignments"
    __table_args__ = (
        db.Index("ix_assignments_date_agent", "date", "agent_id"),
        db.Index("ix_assignments_date_wh", "date", "warehouse_id"),
    )

    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False)
    agent_id = db.Column(db.Integer, db.ForeignKey("agents.id"), nullable=False)
    warehouse_id = db.Column(db.Integer, db.ForeignKey("warehouses.id"), nullable=False)
    orders_count = db.Column(db.Integer, default=0, nullable=False)
    total_km = db.Column(db.Float, default=0.0, nullable=False)
    total_minutes = db.Column(db.Integer, default=0, nullable=False)
    earnings = db.Column(db.Integer, default=0, nullable=False)

    agent = db.relationship("Agent")
    warehouse = db.relationship("Warehouse")


# --- Seed helpers ---
import random
from math import radians, cos


def _random_point_near(lat: float, lon: float, radius_km: float = 10.0) -> tuple[float, float]:
    # Roughly place points within a radius; not geodesically perfect but fine for simulation
    # 1 deg lat ~111 km; 1 deg lon ~111 km * cos(lat)
    max_deg_lat = radius_km / 111.0
    max_deg_lon = radius_km / (111.0 * cos(radians(lat)))
    return lat + random.uniform(-max_deg_lat, max_deg_lat), lon + random.uniform(-max_deg_lon, max_deg_lon)


def seed_warehouses_agents():
    if Warehouse.query.count() > 0:
        return
    # 10 warehouses around a city center (e.g., lat=28.6139, lon=77.2090 for Delhi)
    city_lat, city_lon = 28.6139, 77.2090
    for i in range(10):
        wlat, wlon = _random_point_near(city_lat, city_lon, radius_km=20)
        w = Warehouse(name=f"Warehouse-{i+1}", latitude=wlat, longitude=wlon)
        db.session.add(w)
        db.session.flush()
        for j in range(20):
            a = Agent(name=f"Agent-{i+1}-{j+1}", warehouse_id=w.id, active=True)
            db.session.add(a)
    db.session.commit()


def seed_orders_for_date(target_date: date, total_orders: int = 12000):
    warehouses = Warehouse.query.all()
    if not warehouses:
        raise RuntimeError("Seed warehouses first")

    # Distribute orders roughly evenly across warehouses
    per_wh = total_orders // len(warehouses)
    remainder = total_orders % len(warehouses)
    random.shuffle(warehouses)
    for idx, w in enumerate(warehouses):
        n = per_wh + (1 if idx < remainder else 0)
        for _ in range(n):
            lat, lon = _random_point_near(w.latitude, w.longitude, radius_km=15)
            o = Order(
                warehouse_id=w.id,
                latitude=lat,
                longitude=lon,
                status="pending",
                scheduled_date=target_date,
            )
            db.session.add(o)
    db.session.commit()


def checkin_all_agents_for_date(target_date: date):
    agents = Agent.query.filter_by(active=True).all()
    for a in agents:
        exists = AgentCheckin.query.filter_by(agent_id=a.id, date=target_date).first()
        if not exists:
            db.session.add(AgentCheckin(agent_id=a.id, date=target_date))
    db.session.commit()


