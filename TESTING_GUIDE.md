# 🧪 Testing Guide - Delivery Management System

This guide shows you how to test the system with fresh data, different scenarios, and various configurations.

## 🚀 Quick Start Testing

### 1. **Reset and Create Fresh Data**
```bash
# Clear all existing data
python manage.py reset-data

# Create a custom test scenario
python manage.py test-scenario --warehouses 3 --agents-per-warehouse 5 --orders-per-warehouse 15
```

### 2. **Run Allocation and View Results**
```bash
# Run allocation algorithm
python manage.py run-alloc

# View metrics
python manage.py metrics --date today
```

### 3. **Test via Web UI**
```bash
# Start web server
python app.py

# Open browser to http://localhost:5000
# Use the dashboard to:
# - Check in agents
# - Run allocation
# - View results
```

## 📊 Test Scenarios

### **Scenario 1: Small City (3 warehouses, 4 agents each, 10 orders each)**
```bash
python manage.py reset-data
python manage.py test-scenario --warehouses 3 --agents-per-warehouse 4 --orders-per-warehouse 10
python manage.py run-alloc
python manage.py metrics --date today
```

### **Scenario 2: Medium City (5 warehouses, 6 agents each, 25 orders each)**
```bash
python manage.py reset-data
python manage.py test-scenario --warehouses 5 --agents-per-warehouse 6 --orders-per-warehouse 25
python manage.py run-alloc
python manage.py metrics --date today
```

### **Scenario 3: Large City (8 warehouses, 8 agents each, 40 orders each)**
```bash
python manage.py reset-data
python manage.py test-scenario --warehouses 8 --agents-per-warehouse 8 --orders-per-warehouse 40
python manage.py run-alloc
python manage.py metrics --date today
```

### **Scenario 4: Stress Test (10 warehouses, 10 agents each, 60 orders each)**
```bash
python manage.py reset-data
python manage.py test-scenario --warehouses 10 --agents-per-warehouse 10 --orders-per-warehouse 60
python manage.py run-alloc
python manage.py metrics --date today
```

## 🔄 Testing Different Dates

### **Test Yesterday's Data**
```bash
python manage.py test-scenario --warehouses 3 --agents-per-warehouse 4 --orders-per-warehouse 20 --date 2025-09-28
python manage.py run-alloc --date 2025-09-28
python manage.py metrics --date 2025-09-28
```

### **Test Tomorrow's Data**
```bash
python manage.py test-scenario --warehouses 3 --agents-per-warehouse 4 --orders-per-warehouse 20 --date 2025-09-30
python manage.py run-alloc --date 2025-09-30
python manage.py metrics --date 2025-09-30
```

## 🧪 Advanced Testing

### **Run Comprehensive Test Suite**
```bash
# Run the automated test scenarios
python test_scenarios.py
```

### **Test Deferred Orders**
```bash
# Create scenario with more orders than agents can handle
python manage.py reset-data
python manage.py test-scenario --warehouses 2 --agents-per-warehouse 2 --orders-per-warehouse 50
python manage.py run-alloc
python manage.py metrics --date today
# Check for deferred orders in the metrics
```

### **Test Different Warehouse Locations**
The system automatically creates warehouses in different Indian cities:
- Mumbai Central
- Delhi Airport  
- Bangalore Tech Park
- Chennai Port
- Kolkata Metro
- Hyderabad IT
- Pune Software
- Ahmedabad Business
- Jaipur Heritage
- Lucknow Capital

## 📈 What to Look For in Results

### **Key Metrics to Verify:**
1. **Total Orders Assigned** - Should be close to total orders (some may be deferred)
2. **Distance Constraints** - Each agent should have ≤ 100 km total distance
3. **Time Constraints** - Each agent should have ≤ 600 minutes (10 hours)
4. **Profitability Tiers** - Check if agents hit 25+ or 50+ order thresholds
5. **Deferred Orders** - Orders that couldn't be assigned due to constraints

### **Expected Behavior:**
- ✅ Agents should be assigned orders within their capacity
- ✅ Distance and time constraints should be respected
- ✅ Orders should be distributed fairly among agents
- ✅ Some orders may be deferred if capacity is exceeded
- ✅ Earnings should reflect the profitability tiers (₹25, ₹35, or ₹42 per order)

## 🐛 Troubleshooting

### **If Allocation Fails:**
```bash
# Check if agents are checked in
python manage.py checkin --date today

# Check if orders exist
python manage.py metrics --date today
```

### **If Web UI Shows Errors:**
```bash
# Restart the server
# Press Ctrl+C to stop, then:
python app.py
```

### **If Database Issues:**
```bash
# Reset everything
python manage.py reset-data
python manage.py init-db
```

## 📱 Web UI Testing

### **Dashboard Testing:**
1. Open http://localhost:5000
2. Check if metrics show correct numbers
3. Try "Check In All Agents" button
4. Try "Run Allocation" button
5. Verify success messages appear

### **Navigation Testing:**
1. **Warehouses** - Should show all warehouses with map links
2. **Agents** - Should show all active agents
3. **Orders** - Should show orders by date with status
4. **Assignments** - Should show agent assignments after allocation
5. **Metrics** - Should show detailed performance data

## 🎯 Performance Testing

### **Test System Limits:**
```bash
# Test with maximum realistic load
python manage.py reset-data
python manage.py test-scenario --warehouses 10 --agents-per-warehouse 20 --orders-per-warehouse 60
python manage.py run-alloc
python manage.py metrics --date today
```

### **Monitor System Performance:**
- Check allocation time (should be reasonable for the data size)
- Monitor memory usage
- Verify all constraints are respected
- Check for any errors in the logs

## 📊 Sample Test Results

After running a test scenario, you should see output like:
```
=== Metrics for 2025-09-29 ===
Warehouse Mumbai Central-1: orders=20, km=45.2, min=226, earnings=INR 700
Warehouse Delhi Airport-2: orders=20, km=48.1, min=240, earnings=INR 700
Warehouse Bangalore Tech Park-3: orders=20, km=42.8, min=214, earnings=INR 700
--- Totals ---
Orders=60, km=136.1, min=680, earnings=INR 2100, deferred=0
```

This shows the system is working correctly with all constraints respected!
