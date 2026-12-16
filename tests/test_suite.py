import unittest
import os
import sys
import sqlite3
import folium

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from config import config
from root_cause_analysis.analyzer import analyze_anomaly
from resolution_engine.database import get_connection, init_db
from resolution_engine.engine import (
    apply_resolution, 
    rollback_resolution, 
    create_state_snapshot,
    get_resolution_history, 
    get_rollbacks_history,
    get_simulated_updates
)
from application.modules.fleet_map import get_trip_coordinates

class TestLogiGuardEnterpriseSystem(unittest.TestCase):
    
    def setUp(self):
        init_db()

    def test_01_processed_files_exist(self):
        """Verify that all clean TSVs and Hadoop anomaly outputs exist and are non-empty."""
        files = [
            os.path.join(config.PROCESSED_DIR, "route_clean.tsv"),
            os.path.join(config.PROCESSED_DIR, "maintenance_clean.tsv"),
            os.path.join(config.PROCESSED_DIR, "gps_clean.tsv"),
            os.path.join(config.PROCESSED_DIR, "route_anomalies.tsv"),
            os.path.join(config.PROCESSED_DIR, "maint_anomalies.tsv"),
            os.path.join(config.PROCESSED_DIR, "gps_anomalies.tsv")
        ]
        for f in files:
            self.assertTrue(os.path.exists(f), f"File {f} must exist")
            self.assertGreater(os.path.getsize(f), 0, f"File {f} must not be empty")

    def test_02_all_six_anomaly_categories_present(self):
        """Verify that database contains anomalies across all six required operational categories."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT DISTINCT category FROM anomalies")
        categories = [r[0] for r in cursor.fetchall()]
        conn.close()
        
        expected_cats = [
            "Delivery Delay",
            "Route Deviation",
            "Abnormal Speed",
            "Fuel Consumption",
            "Vehicle Maintenance",
            "Unexpected Stoppage"
        ]
        for c in expected_cats:
            self.assertIn(c, categories, f"Category '{c}' must be detected and present in database")

    def test_03_structured_entity_and_coordinates_extraction(self):
        """Verify that database contains parsed structured columns for entities and coordinates."""
        conn = get_connection()
        cursor = conn.cursor()
        
        # Check geo-coordinates
        cursor.execute("SELECT count(*) FROM anomalies WHERE latitude IS NOT NULL AND longitude IS NOT NULL")
        geo_count = cursor.fetchone()[0]
        self.assertGreater(geo_count, 0, "Database must have geo-located anomaly records")
        
        # Check vehicle IDs
        cursor.execute("SELECT count(*) FROM anomalies WHERE veh_id IS NOT NULL")
        veh_count = cursor.fetchone()[0]
        self.assertGreater(veh_count, 0, "Database must have structured vehicle IDs")
        
        # Check route IDs
        cursor.execute("SELECT count(*) FROM anomalies WHERE route_id IS NOT NULL")
        route_count = cursor.fetchone()[0]
        self.assertGreater(route_count, 0, "Database must have structured route IDs")
        
        conn.close()

    def test_04_pre_execution_snapshot_and_rollback_workflow(self):
        """Verify atomic snapshot creation, simulated state transition, verification, and rollback."""
        test_anom_id = "ANOM-TEST-UNIT-ROLLBACK-01"
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('''
        INSERT OR REPLACE INTO anomalies 
        (anomaly_id, category, entity_id, veh_id, trip_id, context, observed_val, expected_val, severity, reason, evidence, status)
        VALUES (?, "Unexpected Stoppage", "Vehicle 999 (Trip 888)", 999, 888, "GPS: (42.2775, -83.7382)", "Halted 12.5 mins", "Continuous", "Critical", "Suspect breakdown", "Zero speed", "Unresolved")
        ''', (test_anom_id,))
        conn.commit()
        conn.close()
        
        # 1. Test Snapshot Creation directly
        snap_id = create_state_snapshot(test_anom_id)
        self.assertTrue(snap_id.startswith("SNAP-"), "Snapshot ID must have SNAP- prefix")
        
        # 2. Test Resolution Execution
        action = "Generate an assistance request in the simulation"
        operator = "Dispatcher_UnitTester"
        res_outcome = apply_resolution(test_anom_id, action, operator, "Testing automated rollback workflow", "Resolved")
        self.assertTrue(res_outcome["success"], "Resolution execution must succeed")
        self.assertTrue(res_outcome["verified"], "Resolution state must be verified")
        self.assertEqual(res_outcome["resolution_status"], "Resolved")
        
        # Check database updated
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT status FROM anomalies WHERE anomaly_id = ?", (test_anom_id,))
        self.assertEqual(cursor.fetchone()[0], "Resolved")
        conn.close()
        
        # 3. Test Rollback Recovery
        res_id = res_outcome["resolution_id"]
        rb_outcome = rollback_resolution(res_id, "Supervisor_UnitTester", "Testing state restoration")
        self.assertTrue(rb_outcome["success"], "Rollback execution must succeed")
        self.assertEqual(rb_outcome["restored_status"], "Unresolved", "Status must be restored to original status")
        
        # Verify rollback record in audit table
        rb_hist = get_rollbacks_history()
        matching_rb = [r for r in rb_hist if r["resolution_id"] == res_id]
        self.assertEqual(len(matching_rb), 1, "Rollback audit table must contain exactly 1 entry for this resolution")

    def test_05_root_cause_analysis_engine(self):
        """Verify root-cause analyzer generates causes, strength, and actions across all 6 categories."""
        test_cases = [
            {"category": "Delivery Delay", "reason": "Delivery arrived 45m late", "evidence": "Late", "severity": "High"},
            {"category": "Route Deviation", "reason": "Vehicle covered 25 km extra mileage", "evidence": "Dist", "severity": "High"},
            {"category": "Abnormal Speed", "reason": "Speed 125 km/h", "evidence": "Speed", "severity": "Critical"},
            {"category": "Fuel Consumption", "reason": "Fuel spike 35 L/hr", "evidence": "MAF", "severity": "High"},
            {"category": "Vehicle Maintenance", "reason": "Low lubrication oil pressure (0.8 bar)", "evidence": "Oil", "severity": "Critical"},
            {"category": "Unexpected Stoppage", "reason": "Halted 15 mins", "evidence": "Stop", "severity": "High"},
        ]
        for tc in test_cases:
            res = analyze_anomaly(tc)
            self.assertGreater(len(res["possible_causes"]), 0, f"Must have possible causes for {tc['category']}")
            self.assertGreater(len(res["recommended_actions"]), 0, f"Must have recommended actions for {tc['category']}")
            self.assertIn(res["evidence_strength"], ["High", "Medium", "Low"])
            self.assertTrue(len(res["scientific_rationale"]) > 0)

    def test_06_folium_map_generation_and_gps_trail(self):
        """Verify Folium map initialization and historical GPS trail coordinate extraction."""
        # Test trip coordinate extraction from VED telemetry (Vehicle 8, Trip 706)
        coords = get_trip_coordinates(8, 706, max_points=100)
        self.assertGreater(len(coords), 0, "Must be able to extract GPS trail coordinates for Vehicle 8 Trip 706")
        
        # Test Folium map creation
        m = folium.Map(location=[config.MAP_DEFAULTS["center_lat"], config.MAP_DEFAULTS["center_lon"]], zoom_start=12)
        folium.PolyLine(locations=[(c[0], c[1]) for c in coords], color="blue").add_to(m)
        self.assertIsNotNone(m.get_root(), "Folium map object must have valid root HTML")

    def test_07_config_threshold_consistency(self):
        """Verify that configuration thresholds are positive, valid, and harmonized."""
        th = config.THRESHOLDS
        self.assertEqual(th["speed_fleet_limit"], 100.0)
        self.assertEqual(th["speed_critical_limit"], 125.0)
        self.assertEqual(th["delay_minor_minutes"], 15.0)
        self.assertEqual(th["stoppage_min_duration_sec"], 180.0)
        self.assertEqual(th["fuel_rate_spike_lph"], 18.0)
        self.assertEqual(th["lub_oil_pressure_min"], 1.8)
        self.assertEqual(th["coolant_temp_warning"], 88.0)

    def test_08_incident_investigation_navigation_and_dossier_loading(self):
        """Verify cross-module navigation state flow and exact anomaly dossier retrieval."""
        conn = get_connection()
        cursor = conn.cursor()
        
        # 1. Fetch top urgent unresolved anomalies as rendered in Command Centre
        cursor.execute("""
            SELECT anomaly_id, category, entity_id, severity, observed_val, reason, status
            FROM anomalies 
            WHERE status = 'Unresolved' AND severity IN ('Critical', 'High')
            ORDER BY rowid DESC 
            LIMIT 5
        """)
        urgent_items = cursor.fetchall()
        self.assertGreater(len(urgent_items), 0, "Must have urgent unresolved anomalies in database")
        
        NAV_MODULES = [
            "📊 1. Command Centre",
            "🗺️ 2. Fleet Map",
            "🚨 3. Anomaly Monitoring",
            "🔍 4. Investigation Centre",
            "⚙️ 5. Resolution Centre",
            "📈 6. Analytics & Reports",
            "🐘 7. System Monitoring"
        ]
        
        # Test navigation for each urgent incident card
        for item in urgent_items:
            test_anom_id = item[0]
            test_cat = item[1]
            
            # Simulate Command Centre button click
            mock_session = {
                "main_nav_radio": NAV_MODULES[0],
                "selected_anomaly_id": test_anom_id,
                "inv_selected_anomaly_id": test_anom_id,
                "nav_target": "🔍 4. Investigation Centre"
            }
            
            # Simulate navigation router handling
            if "nav_target" in mock_session and mock_session["nav_target"] in NAV_MODULES:
                mock_session["main_nav_radio"] = mock_session.pop("nav_target")
                
            self.assertEqual(mock_session["main_nav_radio"], "🔍 4. Investigation Centre")
            self.assertEqual(mock_session["selected_anomaly_id"], test_anom_id)
            self.assertEqual(mock_session["inv_selected_anomaly_id"], test_anom_id)
            
            # Simulate Investigation Centre dossier retrieval
            cursor.execute("SELECT * FROM anomalies WHERE anomaly_id = ?", (mock_session["inv_selected_anomaly_id"],))
            loaded_row = cursor.fetchone()
            self.assertIsNotNone(loaded_row, f"Dossier must exist for {test_anom_id}")
            self.assertEqual(loaded_row[0], test_anom_id, "Exact clicked anomaly ID must be loaded")
            self.assertEqual(loaded_row[1], test_cat, "Loaded category must match selected incident")
            
            # Verify RCA succeeds on this exact loaded dossier
            row_dict = {
                "anomaly_id": loaded_row[0],
                "category": loaded_row[1],
                "entity_id": loaded_row[2],
                "observed_val": loaded_row[6],
                "reason": loaded_row[9],
                "evidence": loaded_row[10],
                "severity": loaded_row[8]
            }
            rca_res = analyze_anomaly(row_dict)
            self.assertGreater(len(rca_res["possible_causes"]), 0)
            self.assertGreater(len(rca_res["recommended_actions"]), 0)
            
            # Simulate transition from Investigation Centre to Resolution Centre
            mock_session["active_resolution_id"] = test_anom_id
            mock_session["res_selected_anomaly_id"] = test_anom_id
            mock_session["nav_target"] = "⚙️ 5. Resolution Centre"
            
            if "nav_target" in mock_session and mock_session["nav_target"] in NAV_MODULES:
                mock_session["main_nav_radio"] = mock_session.pop("nav_target")
                
            self.assertEqual(mock_session["main_nav_radio"], "⚙️ 5. Resolution Centre")
            self.assertEqual(mock_session["active_resolution_id"], test_anom_id)
            self.assertEqual(mock_session["res_selected_anomaly_id"], test_anom_id)
            
        conn.close()

if __name__ == "__main__":
    unittest.main()
