import os
import click
from datetime import date

from app import create_app, db
from app.models import seed_warehouses_agents, seed_orders_for_date, checkin_all_agents_for_date
from app.scheduler import start_scheduler
from app.services.allocation import run_allocation_for_date
from app.services.metrics import print_metrics_for_date
from app.services.deferment import rollover_deferred_orders


app = create_app()


@click.group()
def cli():
    """Management CLI for Delivery Management System"""


@cli.command("init-db")
def init_db():
    with app.app_context():
        db.create_all()
        click.echo("DB initialized.")


@cli.command("seed")
@click.option("--orders", default=12000, help="Number of orders for today")
@click.option("--date", "date_str", default=None, help="YYYY-MM-DD, default today")
def seed_cmd(orders: int, date_str: str | None):
    target_date = date.today() if not date_str else date.fromisoformat(date_str)
    with app.app_context():
        seed_warehouses_agents()
        seed_orders_for_date(target_date, total_orders=orders)
        click.echo(f"Seeded warehouses, agents, and {orders} orders for {target_date}.")


@cli.command("checkin")
@click.option("--date", "date_str", default=None, help="YYYY-MM-DD, default today")
def checkin_cmd(date_str: str | None):
    target_date = date.today() if not date_str else date.fromisoformat(date_str)
    with app.app_context():
        checkin_all_agents_for_date(target_date)
        click.echo(f"Checked in all agents for {target_date}.")


@cli.command("run-alloc")
@click.option("--date", "date_str", default=None, help="YYYY-MM-DD, default today")
def run_alloc_cmd(date_str: str | None):
    target_date = date.today() if not date_str else date.fromisoformat(date_str)
    with app.app_context():
        rolled = rollover_deferred_orders(target_date)
        click.echo(f"Rolled over {rolled} deferred orders to {target_date}.")
        run_allocation_for_date(target_date)
        click.echo(f"Allocation completed for {target_date}.")


@cli.command("metrics")
@click.option("--date", "date_str", default="today", help="YYYY-MM-DD or 'today'")
def metrics_cmd(date_str: str):
    target_date = date.today() if date_str == "today" else date.fromisoformat(date_str)
    with app.app_context():
        print_metrics_for_date(target_date)


@cli.command("run-scheduler")
def run_scheduler_cmd():
    with app.app_context():
        start_scheduler(app)


@cli.command("reset-data")
def reset_data_cmd():
    """Clear all data and start fresh"""
    with app.app_context():
        from app.models import Warehouse, Agent, Order, AgentCheckin, Assignment
        
        print("🗑️  Clearing all existing data...")
        Assignment.query.delete()
        AgentCheckin.query.delete()
        Order.query.delete()
        Agent.query.delete()
        Warehouse.query.delete()
        db.session.commit()
        print("✅ All data cleared")


@cli.command("test-scenario")
@click.option("--warehouses", default=5, help="Number of warehouses")
@click.option("--agents-per-warehouse", default=4, help="Agents per warehouse")
@click.option("--orders-per-warehouse", default=20, help="Orders per warehouse")
@click.option("--date", "date_str", default=None, help="YYYY-MM-DD, default today")
def test_scenario_cmd(warehouses: int, agents_per_warehouse: int, orders_per_warehouse: int, date_str: str | None):
    """Create a test scenario with custom parameters"""
    target_date = date.today() if not date_str else date.fromisoformat(date_str)
    
    with app.app_context():
        from app.models import Warehouse, Agent, Order, AgentCheckin
        import random
        from math import radians, cos
        
        def _random_point_near(lat, lon, radius_km=5.0):
            max_deg_lat = radius_km / 111.0
            max_deg_lon = radius_km / (111.0 * cos(radians(lat)))
            return lat + random.uniform(-max_deg_lat, max_deg_lat), lon + random.uniform(-max_deg_lon, max_deg_lon)
        
        # Clear existing data
        print("🗑️  Clearing existing data...")
        from app.models import Assignment
        Assignment.query.delete()
        AgentCheckin.query.delete()
        Order.query.delete()
        Agent.query.delete()
        Warehouse.query.delete()
        db.session.commit()
        
        # Create warehouses
        print(f"🏢 Creating {warehouses} warehouses...")
        locations = [
            ("Mumbai Central", 19.0176, 72.8562),
            ("Delhi Airport", 28.5562, 77.1000),
            ("Bangalore Tech Park", 12.9716, 77.5946),
            ("Chennai Port", 13.0827, 80.2707),
            ("Kolkata Metro", 22.5726, 88.3639),
            ("Hyderabad IT", 17.3850, 78.4867),
            ("Pune Software", 18.5204, 73.8567),
            ("Ahmedabad Business", 23.0225, 72.5714),
            ("Jaipur Heritage", 26.9124, 75.7873),
            ("Lucknow Capital", 26.8467, 80.9462)
        ]
        
        warehouse_list = []
        for i in range(warehouses):
            name, lat, lon = locations[i % len(locations)]
            w = Warehouse(name=f"{name}-{i+1}", latitude=lat, longitude=lon)
            db.session.add(w)
            warehouse_list.append(w)
        db.session.commit()
        
        # Create agents
        print(f"👥 Creating {agents_per_warehouse} agents per warehouse...")
        agent_list = []
        for warehouse in warehouse_list:
            for i in range(agents_per_warehouse):
                agent = Agent(
                    name=f"{warehouse.name.split('-')[0]}-Agent-{i+1}",
                    warehouse_id=warehouse.id,
                    active=True
                )
                db.session.add(agent)
                agent_list.append(agent)
        db.session.commit()
        
        # Create orders
        print(f"📦 Creating {orders_per_warehouse} orders per warehouse...")
        order_list = []
        for warehouse in warehouse_list:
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
                order_list.append(order)
        db.session.commit()
        
        # Check in agents
        print(f"✅ Checking in all agents for {target_date}...")
        for agent in agent_list:
            checkin = AgentCheckin(agent_id=agent.id, date=target_date)
            db.session.add(checkin)
        db.session.commit()
        
        print(f"✅ Test scenario created:")
        print(f"   • Warehouses: {len(warehouse_list)}")
        print(f"   • Agents: {len(agent_list)}")
        print(f"   • Orders: {len(order_list)}")
        print(f"   • Date: {target_date}")


if __name__ == "__main__":
    cli()


