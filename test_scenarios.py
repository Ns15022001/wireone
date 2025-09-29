#!/usr/bin/env python3
"""
Test scenarios for the Delivery Management System
Run this script to test different scenarios with fresh data
"""

import os
import sys
from datetime import date, timedelta
from app import create_app, db
from app.models import Warehouse, Agent, Order, AgentCheckin, Assignment

def clear_all_data():
    """Clear all existing data"""
    print("🗑️  Clearing all existing data...")
    
    # Delete in reverse order of dependencies
    Assignment.query.delete()
    AgentCheckin.query.delete()
    Order.query.delete()
    Agent.query.delete()
    Warehouse.query.delete()
    
    db.session.commit()
    print("✅ All data cleared")

def create_test_warehouses():
    """Create 5 test warehouses in different locations"""
    print("🏢 Creating test warehouses...")
    
    # Different city locations for testing
    locations = [
        ("Mumbai Central", 19.0176, 72.8562),
        ("Delhi Airport", 28.5562, 77.1000),
        ("Bangalore Tech Park", 12.9716, 77.5946),
        ("Chennai Port", 13.0827, 80.2707),
        ("Kolkata Metro", 22.5726, 88.3639)
    ]
    
    warehouses = []
    for i, (name, lat, lon) in enumerate(locations, 1):
        w = Warehouse(name=name, latitude=lat, longitude=lon)
        db.session.add(w)
        warehouses.append(w)
    
    db.session.commit()
    print(f"✅ Created {len(warehouses)} warehouses")
    return warehouses

def create_test_agents(warehouses, agents_per_warehouse=4):
    """Create test agents for each warehouse"""
    print(f"👥 Creating {agents_per_warehouse} agents per warehouse...")
    
    agents = []
    for warehouse in warehouses:
        for i in range(agents_per_warehouse):
            agent = Agent(
                name=f"{warehouse.name.split()[0]}-Agent-{i+1}",
                warehouse_id=warehouse.id,
                active=True
            )
            db.session.add(agent)
            agents.append(agent)
    
    db.session.commit()
    print(f"✅ Created {len(agents)} agents")
    return agents

def create_test_orders(warehouses, orders_per_warehouse=20, target_date=None):
    """Create test orders for each warehouse"""
    if target_date is None:
        target_date = date.today()
    
    print(f"📦 Creating {orders_per_warehouse} orders per warehouse for {target_date}...")
    
    import random
    from math import radians, cos
    
    def _random_point_near(lat, lon, radius_km=5.0):
        max_deg_lat = radius_km / 111.0
        max_deg_lon = radius_km / (111.0 * cos(radians(lat)))
        return lat + random.uniform(-max_deg_lat, max_deg_lat), lon + random.uniform(-max_deg_lon, max_deg_lon)
    
    orders = []
    for warehouse in warehouses:
        for i in range(orders_per_warehouse):
            lat, lon = _random_point_near(warehouse.latitude, warehouse.longitude, radius_km=3)
            order = Order(
                warehouse_id=warehouse.id,
                latitude=lat,
                longitude=lon,
                status="pending",
                scheduled_date=target_date
            )
            db.session.add(order)
            orders.append(order)
    
    db.session.commit()
    print(f"✅ Created {len(orders)} orders")
    return orders

def checkin_agents_for_date(target_date):
    """Check in all agents for a specific date"""
    print(f"✅ Checking in all agents for {target_date}...")
    
    agents = Agent.query.filter_by(active=True).all()
    for agent in agents:
        # Check if already checked in
        existing = AgentCheckin.query.filter_by(agent_id=agent.id, date=target_date).first()
        if not existing:
            checkin = AgentCheckin(agent_id=agent.id, date=target_date)
            db.session.add(checkin)
    
    db.session.commit()
    print(f"✅ {len(agents)} agents checked in")

def run_test_scenario(scenario_name, warehouses, agents, orders, target_date):
    """Run a complete test scenario"""
    print(f"\n🧪 Running test scenario: {scenario_name}")
    print("=" * 50)
    
    # Check in agents
    checkin_agents_for_date(target_date)
    
    # Run allocation
    from app.services.allocation import run_allocation_for_date
    print("🚚 Running allocation algorithm...")
    run_allocation_for_date(target_date)
    
    # Show results
    from app.services.metrics import print_metrics_for_date
    print_metrics_for_date(target_date)

def main():
    """Main test function"""
    app = create_app()
    
    with app.app_context():
        print("🚀 Delivery Management System - Test Scenarios")
        print("=" * 60)
        
        # Clear existing data
        clear_all_data()
        
        # Create test data
        warehouses = create_test_warehouses()
        agents = create_test_agents(warehouses, agents_per_warehouse=4)
        
        # Test scenarios
        scenarios = [
            ("Small Load Test", 10),  # 10 orders per warehouse
            ("Medium Load Test", 25), # 25 orders per warehouse  
            ("High Load Test", 40),   # 40 orders per warehouse
        ]
        
        for scenario_name, orders_per_warehouse in scenarios:
            # Clear previous orders
            Order.query.delete()
            Assignment.query.delete()
            db.session.commit()
            
            # Create new orders
            orders = create_test_orders(warehouses, orders_per_warehouse)
            
            # Run scenario
            run_test_scenario(scenario_name, warehouses, agents, orders, date.today())
            
            print("\n" + "="*60)
        
        print("\n🎉 All test scenarios completed!")
        print("\n📊 Summary:")
        print(f"   • Warehouses: {Warehouse.query.count()}")
        print(f"   • Agents: {Agent.query.count()}")
        print(f"   • Orders today: {Order.query.filter_by(scheduled_date=date.today()).count()}")
        print(f"   • Assignments today: {Assignment.query.filter_by(date=date.today()).count()}")

if __name__ == "__main__":
    main()
