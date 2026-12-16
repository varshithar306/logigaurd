# System Architecture & Technical Specifications

## Hadoop-Based Anomaly Detection and Resolution System for Transportation and Logistics

### 1. Architectural Overview

LogiGuard is a multi-tier, big-data analytics and decision-support system engineered to detect operational anomalies across transportation, vehicle mechanical health, and delivery routing datasets.

```
+-----------------------------------------------------------------------------------+
|                            PRESENTATION & OPERATOR LAYER                          |
|                     Streamlit Interactive Web Application (Port 8501)             |
|   [Overview Dashboard] [Anomaly Monitoring] [Root Cause] [Resolution Engine] [Map] |
+-----------------------------------------------------------------------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
|                        DECISION SUPPORT & SIMULATION ENGINE                       |
|   - Root-Cause Reasoning Engine (Scientific Rationale & Causal Analysis)          |
|   - Operator Action Approval Workflow & Confirmation Guards                       |
|   - Simulated State Machine (Delivery, Route, Vehicle, Driver Transitions)       |
|   - Persistent SQLite Database (resolutions.db)                                   |
+-----------------------------------------------------------------------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
|                       APACHE HADOOP 3.4.3 BIG DATA PROCESSING                      |
|                   Ubuntu 26.04 VM (Oracle VirtualBox, User: varshithar306)        |
|                                                                                   |
|   [ HDFS Distributed File System: /bdtdataset/input & /bdtdataset/output ]        |
|   - NameNode (Port 9870) | DataNode (Port 9866) | SecondaryNameNode               |
|                                                                                   |
|   [ YARN Resource Management & Scheduling ]                                       |
|   - ResourceManager (Port 8032/8088) | NodeManager (Port 8042)                   |
|                                                                                   |
|   [ Hadoop Streaming MapReduce Jobs ]                                             |
|   1. Job 1: Route & Delay Anomaly Job (route_clean.tsv -> 34,165 anomalies)        |
|   2. Job 2: Vehicle Maintenance Health Job (maint_clean.tsv -> 11,824 anomalies)  |
|   3. Job 3: GPS Speed, Fuel & Stoppage Job (gps_clean.tsv -> 78 anomalies)        |
+-----------------------------------------------------------------------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
|                         INGESTION & PREPROCESSING LAYER                           |
|   - Automated Preprocessing Pipeline (Python, Pandas, NumPy)                      |
|   - VirtualBox Shared Folder (/mnt/bdtdataset <-> Windows Host Workspace)        |
|   - Raw Datasets: Route Deviation (.xlsx), Vehicle Maintenance (.csv), VED GPS    |
+-----------------------------------------------------------------------------------+
```

### 2. MapReduce Job Specifications

#### Job 1: Route & Delivery Delay Detection
- **Input HDFS**: `/bdtdataset/input/route_clean.tsv` (19.9 MB, 249,231 records)
- **Mapper**: `mapreduce/route/mapper.py`
  - Input: `RouteID, DriverID, StopID, DayOfWeek, IndexP, IndexA, ArrivedTime, EarliestTime, LatestTime, DistanceP, DistanceA, Depot, Delivery`
  - Key: `RouteID_DriverID`
  - Value: Stop sequence and timing attributes
- **Reducer**: `mapreduce/route/reducer.py`
  - Aggregates stops chronologically and mathematically.
  - Detects Delivery Delays (`ArrivedTime > LatestTime`).
  - Detects Route Deviations (`IndexP != IndexA` and `DistanceA > 1.2x DistanceP`).
- **Output HDFS**: `/bdtdataset/output/route_results` (34,165 anomalies)

#### Job 2: Vehicle Maintenance Sensor Anomaly Detection
- **Input HDFS**: `/bdtdataset/input/maintenance_clean.tsv` (1.1 MB, 15,628 records)
- **Mapper**: `mapreduce/maintenance/mapper.py`
  - Clusters engine records by RPM operating band (`RPM_IDLE`, `RPM_LOW_CRUISE`, `RPM_MID_BAND`, `RPM_HIGH_STRESS`).
- **Reducer**: `mapreduce/maintenance/reducer.py`
  - Analyzes multi-sensor physical boundaries:
    - Lubrication oil pressure drops (< 1.8 bar)
    - Coolant overheating (> 88°C)
    - Fuel rail pressure instabilities (< 2.5 or > 7.5 bar)
    - Ground-truth engine condition flags (`engine_condition == 1`)
- **Output HDFS**: `/bdtdataset/output/maint_results` (11,824 anomalies)

#### Job 3: GPS Telemetry (Speed, Fuel, Stoppage) Detection
- **Input HDFS**: `/bdtdataset/input/gps_clean.tsv` (11.8 MB, 150,000 records)
- **Mapper**: `mapreduce/telemetry/mapper.py`
  - Key: `VehId_Trip`
  - Value: `TimestampMs, Latitude, Longitude, SpeedKmh, MAF, FuelRateLph, RPM`
- **Reducer**: `mapreduce/telemetry/reducer.py`
  - Evaluates continuous time-series trajectories:
    - Peak speed breaches (> 100 km/h fleet limit, up to 135 km/h)
    - Fuel consumption spikes (> 18.0 L/hr derived from MAF stoichiometry)
    - Unscheduled stoppages (Zero speed >= 3 minutes mid-trip with engine idling at ~600 RPM)
- **Output HDFS**: `/bdtdataset/output/gps_results` (78 trip anomalies)

### 3. Persistent Database Schema (SQLite)

Located at `resolution_engine/resolutions.db`:
- **Table `anomalies`**: Stores all detected anomalies, observed values, expected benchmarks, severity, and status.
- **Table `resolutions`**: Stores operator decisions, approved actions, operator ID, notes, and simulated outcomes.
- **Table `simulated_records`**: Stores entity state transitions reflecting simulated operational execution.