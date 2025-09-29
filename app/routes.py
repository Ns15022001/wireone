from __future__ import annotations

from datetime import date
from flask import render_template, request, redirect, url_for, flash, jsonify

from . import db
from .models import Warehouse, Agent, Order, Assignment, AgentCheckin
from .services.allocation import run_allocation_for_date
from .services.metrics import print_metrics_for_date
from .services.deferment import rollover_deferred_orders


def init_routes(app):
    @app.route('/')
    def dashboard():
        today = date.today()
        
        # Get basic stats
        total_warehouses = Warehouse.query.count()
        total_agents = Agent.query.count()
        active_agents_today = AgentCheckin.query.filter_by(date=today).count()
        
        # Get today's orders
        pending_orders = Order.query.filter_by(scheduled_date=today, status="pending").count()
        assigned_orders = Order.query.filter_by(scheduled_date=today, status="assigned").count()
        deferred_orders = Order.query.filter_by(scheduled_date=today, status="deferred").count()
        
        # Get today's assignments
        assignments = Assignment.query.filter_by(date=today).all()
        total_orders_assigned = sum(a.orders_count for a in assignments)
        total_km = sum(a.total_km for a in assignments)
        # Apply ₹500 floor when showing cost
        earnings_with_floor = [max(a.earnings, 500) if a.orders_count > 0 else 0 for a in assignments]
        total_earnings = sum(earnings_with_floor)

        avg_earnings_per_agent = total_earnings // max(active_agents_today, 1) if active_agents_today > 0 else 0
        
        return render_template('dashboard.html',
                             total_warehouses=total_warehouses,
                             total_agents=total_agents,
                             active_agents_today=active_agents_today,
                             pending_orders=pending_orders,
                             assigned_orders=assigned_orders,
                             deferred_orders=deferred_orders,
                             total_orders_assigned=total_orders_assigned,
                             total_km=total_km,
                             total_earnings=total_earnings,
                             avg_earnings_per_agent=avg_earnings_per_agent,
                             current_date=today)
    
    @app.route('/warehouses')
    def warehouses():
        warehouses = Warehouse.query.all()
        return render_template('warehouses.html', warehouses=warehouses)
    
    @app.route('/agents')
    def agents():
        agents = Agent.query.filter_by(active=True).all()
        return render_template('agents.html', agents=agents)
    
    @app.route('/orders')
    def orders():
        target_date = request.args.get('date', date.today().isoformat())
        target_date = date.fromisoformat(target_date)
        
        orders = Order.query.filter_by(scheduled_date=target_date).all()
        return render_template('orders.html', orders=orders, target_date=target_date)
    
    @app.route('/assignments')
    def assignments():
        target_date = request.args.get('date', date.today().isoformat())
        target_date = date.fromisoformat(target_date)
        
        assignments = Assignment.query.filter_by(date=target_date).all()
        return render_template('assignments.html', assignments=assignments, target_date=target_date)
    
    @app.route('/metrics')
    def metrics():
        target_date = request.args.get('date', date.today().isoformat())
        target_date = date.fromisoformat(target_date)
        
        assignments = Assignment.query.filter_by(date=target_date).all()
        warehouses = Warehouse.query.all()
        
        # Calculate metrics
        warehouse_stats = {}
        for wh in warehouses:
            wh_assignments = [a for a in assignments if a.warehouse_id == wh.id]
            warehouse_stats[wh.id] = {
                'name': wh.name,
                'orders': sum(a.orders_count for a in wh_assignments),
                'km': sum(a.total_km for a in wh_assignments),
                'minutes': sum(a.total_minutes for a in wh_assignments),
                'earnings': sum(a.earnings for a in wh_assignments),
                'agents': len(wh_assignments)
            }
        
        # Totals
        total_orders = sum(ws['orders'] for ws in warehouse_stats.values())
        total_km = sum(ws['km'] for ws in warehouse_stats.values())
        total_earnings = sum(ws['earnings'] for ws in warehouse_stats.values())
        deferred = Order.query.filter_by(scheduled_date=target_date, status="deferred").count()
        
        return render_template('metrics.html', 
                             warehouse_stats=warehouse_stats,
                             total_orders=total_orders,
                             total_km=total_km,
                             total_earnings=total_earnings,
                             deferred=deferred,
                             target_date=target_date)
    
    @app.route('/run-allocation', methods=['POST'])
    def run_allocation():
        target_date = request.form.get('date', date.today().isoformat())
        target_date = date.fromisoformat(target_date)
        
        try:
            # Rollover deferred orders
            rolled = rollover_deferred_orders(target_date)
            
            # Run allocation
            run_allocation_for_date(target_date)
            
            flash(f'Allocation completed for {target_date}. Rolled over {rolled} deferred orders.', 'success')
        except Exception as e:
            flash(f'Error running allocation: {str(e)}', 'error')
        
        return redirect(url_for('dashboard'))
    
    @app.route('/checkin-agents', methods=['POST'])
    def checkin_agents():
        target_date = request.form.get('date', date.today().isoformat())
        target_date = date.fromisoformat(target_date)
        
        try:
            from .models import checkin_all_agents_for_date
            checkin_all_agents_for_date(target_date)
            flash(f'All agents checked in for {target_date}', 'success')
        except Exception as e:
            flash(f'Error checking in agents: {str(e)}', 'error')
        
        return redirect(url_for('dashboard'))
    
    @app.route('/api/metrics/<date_str>')
    def api_metrics(date_str):
        target_date = date.fromisoformat(date_str)
        assignments = Assignment.query.filter_by(date=target_date).all()
        
        data = {
            'date': target_date.isoformat(),
            'warehouses': [],
            'totals': {}
        }
        
        warehouses = Warehouse.query.all()
        for wh in warehouses:
            wh_assignments = [a for a in assignments if a.warehouse_id == wh.id]
            data['warehouses'].append({
                'name': wh.name,
                'orders': sum(a.orders_count for a in wh_assignments),
                'km': sum(a.total_km for a in wh_assignments),
                'earnings': sum(a.earnings for a in wh_assignments)
            })
        
        data['totals'] = {
            'orders': sum(ws['orders'] for ws in data['warehouses']),
            'km': sum(ws['km'] for ws in data['warehouses']),
            'earnings': sum(ws['earnings'] for ws in data['warehouses'])
        }
        
        return jsonify(data)
    
    return app
