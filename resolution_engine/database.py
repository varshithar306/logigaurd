import sqlite3
import os
import sys
import re
import json

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from config import config

def get_connection():
    os.makedirs(os.path.dirname(config.DATABASE_PATH), exist_ok=True)
    conn = sqlite3.connect(config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    # 1. Enhanced Anomalies Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS anomalies (
        anomaly_id TEXT PRIMARY KEY,
        category TEXT NOT NULL,
        entity_id TEXT,
        veh_id INTEGER,
        trip_id INTEGER,
        route_id INTEGER,
        driver_id INTEGER,
        stop_id INTEGER,
        latitude REAL,
        longitude REAL,
        context TEXT,
        observed_val TEXT,
        expected_val TEXT,
        severity TEXT,
        reason TEXT,
        evidence TEXT,
        status TEXT DEFAULT "Unresolved",
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # 2. State Backups / Pre-execution Snapshots
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS state_backups (
        snapshot_id TEXT PRIMARY KEY,
        anomaly_id TEXT NOT NULL,
        original_status TEXT NOT NULL,
        state_payload_json TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # 3. Resolutions Audit Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS resolutions (
        resolution_id INTEGER PRIMARY KEY AUTOINCREMENT,
        anomaly_id TEXT NOT NULL,
        category TEXT,
        entity_id TEXT,
        selected_action TEXT NOT NULL,
        operator_name TEXT NOT NULL,
        notes TEXT,
        snapshot_id TEXT,
        simulated_outcome TEXT,
        resolution_status TEXT DEFAULT "Resolved",
        executed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (anomaly_id) REFERENCES anomalies (anomaly_id),
        FOREIGN KEY (snapshot_id) REFERENCES state_backups (snapshot_id)
    )
    ''')
    
    # 4. Simulated Operational State Transitions
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS simulated_records (
        record_id INTEGER PRIMARY KEY AUTOINCREMENT,
        anomaly_id TEXT NOT NULL,
        entity_id TEXT,
        action_applied TEXT,
        previous_state TEXT,
        new_state TEXT,
        snapshot_id TEXT,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # 5. Resolution Rollbacks Audit Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS resolution_rollbacks (
        rollback_id INTEGER PRIMARY KEY AUTOINCREMENT,
        resolution_id INTEGER NOT NULL,
        anomaly_id TEXT NOT NULL,
        snapshot_id TEXT NOT NULL,
        restored_status TEXT NOT NULL,
        restored_state TEXT NOT NULL,
        operator_name TEXT NOT NULL,
        reason TEXT,
        rolled_back_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    conn.commit()
    conn.close()
    print(f"[Database] Schema initialized with snapshots, rollbacks, and structured entity fields at {config.DATABASE_PATH}")

def parse_entity_and_coordinates(cat, entity, ctx):
    veh_id = None
    trip_id = None
    route_id = None
    driver_id = None
    stop_id = None
    lat = None
    lon = None
    
    # Parse GPS coordinates
    gps_match = re.search(r'\(?([0-9]{2}\.[0-9]+),\s*(-?[0-9]{2,3}\.[0-9]+)\)?', ctx)
    if gps_match:
        try:
            lat = float(gps_match.group(1))
            lon = float(gps_match.group(2))
        except ValueError:
            pass
            
    # Parse Vehicle & Trip IDs
    v_match = re.search(r'Vehicle\s+(\d+)\s*\(Trip\s+(\d+)\)', entity)
    if v_match:
        veh_id = int(v_match.group(1))
        trip_id = int(v_match.group(2))
        
    # Parse Route, Driver, Stop IDs
    r_match = re.search(r'Route\s+(\d+)\s*/\s*Driver\s+(\d+)(?:\s*\(Stop\s+(\d+)\))?', entity)
    if r_match:
        route_id = int(r_match.group(1))
        driver_id = int(r_match.group(2))
        if r_match.group(3):
            stop_id = int(r_match.group(3))
            
    return veh_id, trip_id, route_id, driver_id, stop_id, lat, lon

def load_anomalies_from_tsv(tsv_path):
    if not os.path.exists(tsv_path):
        return 0
    conn = get_connection()
    cursor = conn.cursor()
    inserted = 0
    with open(tsv_path, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            parts = line.strip().split('\t')
            if len(parts) >= 9:
                anom_id, cat, entity, ctx, obs, exp, sev, reason, evid = parts[:9]
                veh_id, trip_id, route_id, driver_id, stop_id, lat, lon = parse_entity_and_coordinates(cat, entity, ctx)
                
                cursor.execute('''
                INSERT OR IGNORE INTO anomalies 
                (anomaly_id, category, entity_id, veh_id, trip_id, route_id, driver_id, stop_id, latitude, longitude, context, observed_val, expected_val, severity, reason, evidence, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, "Unresolved")
                ''', (anom_id, cat, entity, veh_id, trip_id, route_id, driver_id, stop_id, lat, lon, ctx, obs, exp, sev, reason, evid))
                inserted += cursor.rowcount
    conn.commit()
    conn.close()
    return inserted

def populate_all_anomalies():
    init_db()
    c1 = load_anomalies_from_tsv(os.path.join(config.PROCESSED_DIR, "route_anomalies.tsv"))
    c2 = load_anomalies_from_tsv(os.path.join(config.PROCESSED_DIR, "maint_anomalies.tsv"))
    c3 = load_anomalies_from_tsv(os.path.join(config.PROCESSED_DIR, "gps_anomalies.tsv"))
    print(f"[Database] Loaded {c1 + c2 + c3} anomalies into persistent database with parsed entities and GPS coordinates!")
    return c1 + c2 + c3

if __name__ == "__main__":
    populate_all_anomalies()