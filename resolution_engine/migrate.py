import sqlite3
import re
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from resolution_engine.database import get_connection, init_db, parse_entity_and_coordinates

def migrate():
    init_db()
    conn = get_connection()
    cursor = conn.cursor()
    
    # Check existing columns in anomalies
    cursor.execute("PRAGMA table_info(anomalies)")
    existing_cols = [c[1] for c in cursor.fetchall()]
    
    needed_cols = [
        ("veh_id", "INTEGER"),
        ("trip_id", "INTEGER"),
        ("route_id", "INTEGER"),
        ("driver_id", "INTEGER"),
        ("stop_id", "INTEGER"),
        ("latitude", "REAL"),
        ("longitude", "REAL"),
        ("updated_at", "TIMESTAMP")
    ]
    
    for col_name, col_type in needed_cols:
        if col_name not in existing_cols:
            print(f"[Migration] Adding column {col_name} to anomalies table...")
            cursor.execute(f"ALTER TABLE anomalies ADD COLUMN {col_name} {col_type}")
            
    # Now update all records that have null entity/coordinates
    cursor.execute("SELECT anomaly_id, category, entity_id, context FROM anomalies WHERE veh_id IS NULL AND route_id IS NULL")
    rows = cursor.fetchall()
    print(f"[Migration] Parsing entities & coordinates for {len(rows)} records...")
    
    batch = []
    for r in rows:
        anom_id, cat, entity, ctx = r["anomaly_id"], r["category"], r["entity_id"], r["context"]
        veh_id, trip_id, route_id, driver_id, stop_id, lat, lon = parse_entity_and_coordinates(cat, entity, ctx)
        batch.append((veh_id, trip_id, route_id, driver_id, stop_id, lat, lon, anom_id))
        if len(batch) >= 2000:
            cursor.executemany('''
            UPDATE anomalies 
            SET veh_id = ?, trip_id = ?, route_id = ?, driver_id = ?, stop_id = ?, latitude = ?, longitude = ?
            WHERE anomaly_id = ?
            ''', batch)
            conn.commit()
            batch = []
            
    if batch:
        cursor.executemany('''
        UPDATE anomalies 
        SET veh_id = ?, trip_id = ?, route_id = ?, driver_id = ?, stop_id = ?, latitude = ?, longitude = ?
        WHERE anomaly_id = ?
        ''', batch)
        conn.commit()
        
    print("[Migration] Entity and coordinates migration complete!")
    
    # Check count of records with coordinates
    cursor.execute("SELECT count(*) FROM anomalies WHERE latitude IS NOT NULL")
    geo_count = cursor.fetchone()[0]
    cursor.execute("SELECT count(*) FROM anomalies WHERE veh_id IS NOT NULL")
    veh_count = cursor.fetchone()[0]
    cursor.execute("SELECT count(*) FROM anomalies WHERE route_id IS NOT NULL")
    route_count = cursor.fetchone()[0]
    print(f"[Migration] Statistics: Geo-located: {geo_count}, Vehicles: {veh_count}, Routes: {route_count}")
    conn.close()

if __name__ == "__main__":
    migrate()