import sys
import os
import sqlite3
import json
import time
from datetime import datetime

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from resolution_engine.database import get_connection

def create_state_snapshot(anomaly_id):
    """
    Creates an atomic recoverable snapshot in state_backups before applying any change.
    Returns snapshot_id if successful, or raises an Exception.
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM anomalies WHERE anomaly_id = ?", (anomaly_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise ValueError(f"Cannot create snapshot: Anomaly {anomaly_id} does not exist.")
        
    payload = dict(row)
    snapshot_id = f"SNAP-{anomaly_id}-{int(time.time()*1000)}"
    original_status = payload.get("status", "Unresolved")
    
    cursor.execute('''
    INSERT INTO state_backups (snapshot_id, anomaly_id, original_status, state_payload_json)
    VALUES (?, ?, ?, ?)
    ''', (snapshot_id, anomaly_id, original_status, json.dumps(payload)))
    
    conn.commit()
    
    # Verify backup exists in database
    cursor.execute("SELECT count(*) FROM state_backups WHERE snapshot_id = ?", (snapshot_id,))
    verified = cursor.fetchone()[0] == 1
    conn.close()
    
    if not verified:
        raise RuntimeError(f"Snapshot verification failed for {snapshot_id}")
        
    return snapshot_id

def apply_resolution(anomaly_id, selected_action, operator_name, notes="", resolution_status="Resolved"):
    """
    Simulates execution of approved operator action with pre-execution snapshot,
    state transition, verification, and audit logging.
    """
    if not operator_name or not operator_name.strip():
        return {"success": False, "message": "Operator name/ID is required for operational authorization."}
    if not selected_action or not selected_action.strip():
        return {"success": False, "message": "A specific corrective action must be selected."}
        
    try:
        # Step 1: Pre-execution Snapshot / Backup
        snapshot_id = create_state_snapshot(anomaly_id)
    except Exception as e:
        return {"success": False, "message": f"Pre-execution backup failed. Operation aborted: {str(e)}"}
        
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM anomalies WHERE anomaly_id = ?", (anomaly_id,))
    anom = cursor.fetchone()
    cat = anom["category"]
    entity = anom["entity_id"]
    prev_state = f"Status: {anom['status']}; Severity: {anom['severity']}"
    
    # Step 2: Derive category-tailored simulated operational outcome
    if cat == "Delivery Delay":
        new_state = f"RESCHEDULED (+30m): Delivery window shifted. Action: {selected_action}"
        outcome = "Simulated delivery arrival window extended. Automated client ETA update dispatched via telematics."
    elif cat == "Route Deviation":
        new_state = f"ROUTE RE-OPTIMIZED: Dynamic waypoint update pushed. Action: {selected_action}"
        outcome = "Simulated turn-by-turn route correction broadcast to cab terminal; impedance weights adjusted."
    elif cat == "Abnormal Speed":
        new_state = f"SPEED WARNING LOGGED: Safety debrief scheduled. Action: {selected_action}"
        outcome = "Simulated speed restriction advisory logged in telematics. Driver safety coaching module queued."
    elif cat == "Fuel Consumption":
        new_state = f"FUEL AUDIT ACTIVE: Diagnostic work order created. Action: {selected_action}"
        outcome = "Simulated maintenance ticket #FUEL-4089 issued for injector cleaning and airflow sensor test."
    elif cat == "Vehicle Maintenance":
        new_state = f"WORK ORDER ACTIVE: Mechanical bay inspection scheduled. Action: {selected_action}"
        outcome = "Simulated depot work order #MAINT-8832 dispatched. Vehicle scheduled for mechanical inspection."
    elif cat == "Unexpected Stoppage":
        new_state = f"DISPATCH LOGGED: Driver check-in completed. Action: {selected_action}"
        outcome = "Simulated fleet controller contact logged. Roadside assistance or traffic delay notation attached."
    else:
        new_state = f"RESOLVED: {selected_action}"
        outcome = "Action applied and state recorded."

    # Step 3: Update anomaly record
    cursor.execute('''
    UPDATE anomalies 
    SET status = ?, updated_at = CURRENT_TIMESTAMP 
    WHERE anomaly_id = ?
    ''', (resolution_status, anomaly_id))
    
    # Step 4: Insert persistent resolution audit record
    cursor.execute('''
    INSERT INTO resolutions (anomaly_id, category, entity_id, selected_action, operator_name, notes, snapshot_id, simulated_outcome, resolution_status)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (anomaly_id, cat, entity, selected_action, operator_name, notes, snapshot_id, outcome, resolution_status))
    resolution_id = cursor.lastrowid
    
    # Step 5: Insert simulated record transition
    cursor.execute('''
    INSERT INTO simulated_records (anomaly_id, entity_id, action_applied, previous_state, new_state, snapshot_id)
    VALUES (?, ?, ?, ?, ?, ?)
    ''', (anomaly_id, entity, selected_action, prev_state, new_state, snapshot_id))
    
    conn.commit()
    
    # Step 6: Verify final state
    cursor.execute("SELECT status FROM anomalies WHERE anomaly_id = ?", (anomaly_id,))
    verified_status = cursor.fetchone()["status"]
    conn.close()
    
    is_verified = (verified_status == resolution_status)
    
    return {
        "success": is_verified,
        "resolution_id": resolution_id,
        "anomaly_id": anomaly_id,
        "category": cat,
        "selected_action": selected_action,
        "operator": operator_name,
        "snapshot_id": snapshot_id,
        "simulated_outcome": outcome,
        "previous_state": prev_state,
        "new_state": new_state,
        "resolution_status": resolution_status,
        "verified": is_verified
    }

def rollback_resolution(resolution_id, operator_name, reason="Operational review rollback"):
    """
    Rolls back an executed resolution to its pre-execution state using the snapshot backup.
    """
    if not operator_name or not operator_name.strip():
        return {"success": False, "message": "Operator name/ID is required to authorize rollback."}
        
    conn = get_connection()
    cursor = conn.cursor()
    
    # 1. Fetch resolution
    cursor.execute("SELECT * FROM resolutions WHERE resolution_id = ?", (resolution_id,))
    res_row = cursor.fetchone()
    if not res_row:
        conn.close()
        return {"success": False, "message": f"Resolution ID {resolution_id} not found."}
        
    anomaly_id = res_row["anomaly_id"]
    snapshot_id = res_row["snapshot_id"]
    
    if not snapshot_id:
        conn.close()
        return {"success": False, "message": "No snapshot ID associated with this resolution. Rollback impossible."}
        
    # 2. Fetch snapshot
    cursor.execute("SELECT * FROM state_backups WHERE snapshot_id = ?", (snapshot_id,))
    snap_row = cursor.fetchone()
    if not snap_row:
        conn.close()
        return {"success": False, "message": f"State snapshot {snapshot_id} not found."}
        
    original_status = snap_row["original_status"]
    payload = json.loads(snap_row["state_payload_json"])
    
    # 3. Restore state in anomalies
    cursor.execute('''
    UPDATE anomalies 
    SET status = ?, updated_at = CURRENT_TIMESTAMP 
    WHERE anomaly_id = ?
    ''', (original_status, anomaly_id))
    
    # 4. Mark resolution as Rolled Back
    cursor.execute('''
    UPDATE resolutions 
    SET resolution_status = 'Rolled Back', notes = notes || ' [ROLLED BACK by ' || ? || ']'
    WHERE resolution_id = ?
    ''', (operator_name, resolution_id))
    
    # 5. Insert rollback audit record
    restored_state = f"Restored to original status '{original_status}' from snapshot {snapshot_id}"
    cursor.execute('''
    INSERT INTO resolution_rollbacks (resolution_id, anomaly_id, snapshot_id, restored_status, restored_state, operator_name, reason)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (resolution_id, anomaly_id, snapshot_id, original_status, restored_state, operator_name, reason))
    
    # 6. Record state rollback in simulated_records
    cursor.execute('''
    INSERT INTO simulated_records (anomaly_id, entity_id, action_applied, previous_state, new_state, snapshot_id)
    VALUES (?, ?, 'ROLLBACK', 'Action Rolled Back', ?, ?)
    ''', (anomaly_id, res_row["entity_id"], restored_state, snapshot_id))
    
    conn.commit()
    
    # Verify restoration
    cursor.execute("SELECT status FROM anomalies WHERE anomaly_id = ?", (anomaly_id,))
    verified_status = cursor.fetchone()["status"]
    conn.close()
    
    return {
        "success": (verified_status == original_status),
        "resolution_id": resolution_id,
        "anomaly_id": anomaly_id,
        "snapshot_id": snapshot_id,
        "restored_status": verified_status,
        "operator": operator_name,
        "message": f"Successfully rolled back resolution #{resolution_id}. Anomaly {anomaly_id} restored to '{verified_status}'."
    }

def get_resolution_history(limit=100):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
    SELECT r.resolution_id, r.anomaly_id, r.category, r.entity_id, r.selected_action, 
           r.operator_name, r.executed_at, r.simulated_outcome, r.resolution_status, r.snapshot_id, a.severity
    FROM resolutions r
    LEFT JOIN anomalies a ON r.anomaly_id = a.anomaly_id
    ORDER BY r.executed_at DESC
    LIMIT ?
    ''', (limit,))
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows

def get_rollbacks_history(limit=50):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
    SELECT rollback_id, resolution_id, anomaly_id, snapshot_id, restored_status, restored_state, operator_name, reason, rolled_back_at
    FROM resolution_rollbacks
    ORDER BY rolled_back_at DESC
    LIMIT ?
    ''', (limit,))
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows

def get_simulated_updates(limit=50):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
    SELECT record_id, anomaly_id, entity_id, action_applied, previous_state, new_state, snapshot_id, updated_at
    FROM simulated_records
    ORDER BY updated_at DESC
    LIMIT ?
    ''', (limit,))
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows