# Academic Project Report: Hadoop-Based Transportation Anomaly Detection and Resolution System

**Course:** Big Data Tools and Techniques  
**Academic Year:** 2026  
**Technologies:** Apache Hadoop 3.4.3, HDFS, YARN, Hadoop Streaming, Python, Pandas, SQLite, Streamlit, Plotly  

---

## 1. Executive Summary

This project implements an end-to-end, enterprise-grade decision-support system for transportation and logistics operations. By coupling the distributed storage and parallel processing power of **Apache Hadoop 3.4.3 MapReduce** with statistical and telematics analytics in **Python**, the platform detects operational anomalies across six critical logistics categories:
1. **Delivery Delays**
2. **Route Deviations**
3. **Abnormal Vehicle Speeds**
4. **Fuel Consumption Anomalies**
5. **Vehicle Mechanical Maintenance Issues**
6. **Unexpected Vehicle Stoppages**

Beyond identification, the system features an **Intelligent Decision-Support & Resolution Engine** that explains the telemetric evidence behind each anomaly, generates qualified possible causes, and allows fleet controllers to select, approve, and simulate corrective operational mitigations with full audit persistence.

---

## 2. Problem Statement & Motivation

Modern logistics fleets generate massive volumes of continuous telemetry from onboard engine sensors, GPS receivers, and dispatch databases. Conventional centralized database systems struggle with:
1. **Volume and Velocity:** Thousands of delivery routes with millions of continuous sensor readings overwhelm standard single-node relational databases.
2. **Alert Fatigue without Context:** Primitive threshold alerts notify operators of problems without providing corroborating evidence or identifying root causes.
3. **Lack of Resolution Tracking:** Most monitoring dashboards display alerts but provide no structured mechanism to approve, simulate, and persist corrective operational actions.

To address these challenges, this system harnesses Apache Hadoop MapReduce to perform distributed anomaly extraction across raw datasets, pairing the output with an interactive operator resolution platform.

---

## 3. Dataset Characteristics & Limitations

| Dataset | Format | Volume | Key Features | Limitations & Scientific Treatment |
| :--- | :--- | :--- | :--- | :--- |
| **Route Deviation** | Excel (.xlsx) | 249,231 records | Route ID, Driver ID, Stop ID, IndexP, IndexA, Arrived Time, Earliest/Latest Time, DistanceP, DistanceA | Time is relative minutes from dispatch; no absolute calendar date. |
| **Vehicle Maintenance** | CSV (.csv) | 15,628 records | RPM, Lubrication Oil Pressure, Fuel Pressure, Coolant Pressure, Oil/Coolant Temp, Engine Condition (0/1) | Lacks individual vehicle IDs/timestamps. Tracked via deterministic record identifiers. |
| **Vehicle Speed (VED Telemetry)** | 54 Weekly CSVs | ~30 Million records | VehId, Trip, Timestamp, Latitude, Longitude, Speed, MAF, Fuel Rate, RPM | Personal vehicle telemetry; treated as supplemental fleet telematics. Fuel rate derived via stoichiometric MAF conversion (`MAF * 0.3312 L/hr`) where direct sensor is sparse. |

---

## 4. Big Data MapReduce Processing Methodology

The computational core runs on **Apache Hadoop 3.4.3** with **HDFS** and **YARN**:

### Pipeline Execution:
1. **Preprocessing:** Python transforms raw heterogenous Excel and CSV datasets into standardized, tab-separated files (`route_clean.tsv`, `maintenance_clean.tsv`, `gps_clean.tsv`).
2. **HDFS Storage:** Data is staged in distributed HDFS directory `/bdtdataset/input/`.
3. **MapReduce Jobs:** Three separate jobs are submitted via Hadoop Streaming:
   - **Job 1 (Route & Delays):** Keyed by `RouteID_DriverID`, reducing across planned vs actual stop sequence and arrival deadlines. Generated **34,165** anomalies.
   - **Job 2 (Vehicle Maintenance):** Keyed by RPM operational clusters (`RPM_IDLE`, `RPM_LOW_CRUISE`, `RPM_HIGH_STRESS`), evaluating multi-sensor threshold violations. Generated **11,824** anomalies.
   - **Job 3 (GPS Telemetry):** Keyed by `VehId_Trip`, processing chronological trajectories for overspeeding (>100 km/h), fuel burn spikes (>18 L/hr), and idle mid-trip stoppages (>=3 min). Generated **78** trip anomalies.
4. **HDFS Output:** Results are written to `/bdtdataset/output/` and indexed into the local decision database.

---

## 5. Decision-Support & Simulation Workflow

For each detected anomaly:
1. **Dossier Inspection:** Operator reviews observed vs reference values and supporting sensor data.
2. **Causal Reasoning:** The system presents qualified possible causes with explicit confidence ratings (High / Medium).
3. **Operator Approval:** The operator selects an appropriate corrective mitigation, enters notes, and confirms approval.
4. **Simulated State Transition:** The system transitions entity state:
   - *Delivery Delay:* Rescheduled window (+30m); Customer notification sent.
   - *Route Deviation:* Realigned waypoints pushed to vehicle navigation.
   - *Abnormal Speed:* In-cab audio advisory logged; Driver safety debrief pending.
   - *Fuel Anomaly:* Diagnostic work order issued for fuel injection and airflow.
   - *Maintenance Issue:* Vehicle grounded for depot bay mechanical inspection.
   - *Unexpected Stoppage:* Dispatch controller check-in recorded.
5. **Persistence:** All actions and state changes survive application restarts in SQLite.

---

## 6. Verification and Validation Results

- **Unit & Integration Tests:** 4/4 automated tests passed (`tests/test_suite.py`).
- **Hadoop YARN Execution:** All 3 Hadoop Streaming jobs successfully completed with exit code 0.
- **HDFS Integrity:** Validated across DataNode reports with 0 corrupt blocks.
- **Application Validation:** Streamlit dashboard verified across all 6 required modules with responsive Plotly visualizations.