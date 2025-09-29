## Delivery Management System (Flask)

**Goal**: Automatically assign delivery orders to agents respecting distance/time caps and maximizing profitability tiers.

### Tech Stack
- **Framework**: Flask (Python)
- **DB**: SQLite by default; supports PostgreSQL via `DATABASE_URL`
- **ORM**: SQLAlchemy + Flask-Migrate
- **Background**: APScheduler (daily 07:00 job)
- **CLI**: Click via `manage.py`
- **Tests**: Pytest (optional)

### Quick Start
1. Create and activate a virtualenv.
2. Install deps:
   ```bash
   pip install -r requirements.txt
   ```
3. Configure env (optional): copy `.env.example` to `.env` and edit.
4. Initialize DB and seed data:
   ```bash
   python manage.py init-db
   python manage.py seed --orders 12000
   ```
5. **Web UI** (recommended):
   ```bash
   python app.py
   ```
   Then open http://localhost:5000 in your browser.
6. **CLI** (alternative):
   ```bash
   python manage.py run-alloc
   python manage.py metrics --date today
   ```
7. Start background scheduler (runs daily at 07:00):
   ```bash
   python manage.py run-scheduler
   ```

### Core Concepts
- Agents check in at their warehouse for a given day.
- Orders are pre-assigned to a warehouse with geo-coordinates.
- A daily background job fetches checked-in agents and pending orders and runs the allocator.
- The allocator uses a greedy, fair round-robin nearest-neighbor heuristic per warehouse:
  - Builds each agent route starting at the warehouse, selecting the nearest feasible order.
  - Respects daily caps: 100 km distance, 10 hours (600 min). Travel time uses 1 km = 5 min.
  - Includes return-to-warehouse distance at end of route.
  - Unassignable orders are deferred to next day.
- Profitability tiers applied per agent after allocation:
  - 50+ orders: ₹42/order
  - 25–49 orders: ₹35/order
  - <25 orders: ₹25/order (assumption)
  - Each agent should target ≥ ₹500/day where feasible under constraints.

### Assumptions
- Travel time only; no explicit service time per stop.
- Base rate for <25 orders assumed ₹25/order (not specified in prompt).
- All orders are deliverable within city bounds; coordinates are simulated around warehouse clusters.
- Agents must end their route at the warehouse; return distance counts toward caps.

### Web UI Features
- **Dashboard**: Overview with key metrics and quick actions
- **Warehouses**: View warehouse locations with map links
- **Agents**: List all active delivery agents
- **Orders**: Browse orders by date with status filtering
- **Assignments**: View agent assignments and performance
- **Metrics**: Detailed performance analytics
- **Operations**: Check-in agents and run allocation with one click

### Commands
- `python app.py` – Start web UI (recommended)
- `python manage.py init-db` – Create schema and apply migrations.
- `python manage.py seed --orders N` – Seed 10 warehouses, 20 agents each, and N orders for today.
- `python manage.py checkin --date YYYY-MM-DD` – Check-in all agents for date (default today).
- `python manage.py run-alloc --date YYYY-MM-DD` – Run allocation once for date.
- `python manage.py metrics --date YYYY-MM-DD|today` – Print summary metrics.
- `python manage.py run-scheduler` – Start scheduler (alloc at 07:00 daily).

### Metrics Reported
- Orders per agent, total km, total minutes, earnings, cost.
- Total deferred orders.
- Warehouse-level aggregates.

### Repository & Review
- Make a private GitHub repo and push this code.
- Add collaborators: `Joybaruah`, `aravind08`, `HackX-IN`, `Dhanush1357`.
- Include screenshots of CLI outputs for allocation and metrics in the repo.

### Tests (optional)
Run:
```bash
pytest -q
```

### What is the fear of long words called?
**Hippopotomonstrosesquipedaliophobia.**


