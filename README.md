# LogiGuard: Enterprise Fleet Operations & Decision-Support Platform

An intelligent, enterprise-grade decision-support platform for transportation and logistics monitoring, powered by **Apache Hadoop 3.4.3 MapReduce**, **HDFS**, **YARN**, **Python**, **Folium**, **SQLite**, and **Streamlit**.

---

## 🌟 Key Features

1. **Seven Dedicated Operational Modules:**
   - **Command Centre:** Live fleet KPIs, operational alert triage, severity distributions, and quick-action incident cards.
   - **Interactive Fleet Map:** Real geographic telemetry using OpenStreetMap and Folium with unexpected stoppage pins, speeding markers, and historical vehicle trajectory trails.
   - **Anomaly Monitoring:** Searchable, structured registry across all 6 categories with category-specific columns and entity drill-downs.
   - **Investigation Centre:** Deep-dive forensic dossier for every anomaly featuring sensor violation envelopes, causal hypotheses, and impact assessments.
   - **Resolution Centre:** Multi-stage decision-support engine with pre-execution atomic state snapshots, simulated execution, verification, and a **Rollback Console**.
   - **Analytics & Reports:** Detailed telemetry distributions, resolution performance metrics, and CSV report export.
   - **System Monitoring:** Live Hadoop 3.4.3 cluster health, HDFS file system explorer, and YARN execution statistics.
2. **Six Operational Anomaly Categories:**
   - **Delivery Delay Detection:** Compares planned windows vs actual arrival times (`route deviation.xlsx`).
   - **Route Deviation Detection:** Quantifies stop sequence reordering and distance expansion (>20%).
   - **Abnormal Vehicle Speed Detection:** Detects excessive speeds (>100 km/h) and harsh braking from GPS telemetry.
   - **Fuel Consumption Anomaly Detection:** Identifies fuel burn spikes via stoichiometric MAF analysis.
   - **Vehicle Maintenance Anomaly Detection:** Flags multi-sensor failures (oil pressure loss <1.8 bar, coolant overheating >88°C).
   - **Unexpected Vehicle Stoppage Detection:** Discovers unscheduled mid-trip stoppages (>=3 min) with engine idling.
3. **Genuine Apache Hadoop 3.4.3 Processing:** Distributed MapReduce processing via Hadoop Streaming over HDFS and YARN.
4. **Pre-Execution Snapshots & Rollback Recovery:** Atomic backups created in SQLite before every operational transition, allowing full rollback restoration.

---

## 🚀 Quick Start Guide

### 1. Requirements
- Python 3.10+ (Verified on Python 3.14)
- Packages: `pip install -r requirements.txt`
- Apache Hadoop 3.4.3 running in Ubuntu VM (Single-node cluster with NameNode, DataNode, ResourceManager, NodeManager).

### 2. Launch the Application
Double-click `run_dashboard.bat` or run:
```bash
streamlit run application/app.py
```
Open your browser at `http://localhost:8501`.

### 3. Re-Execute the Hadoop Pipeline
Double-click `run_pipeline.bat` or run:
```bash
python preprocessing/preprocess.py
python hadoop/hadoop_runner.py
python resolution_engine/database.py
```

### 4. Run Automated Tests
```bash
python tests/test_suite.py
```

---

## 📂 Project Architecture

```
bdtdataset/
├── application/
│   ├── app.py                     # 7-module Enterprise Fleet Operations Platform
│   └── modules/
│       ├── fleet_map.py           # Interactive Folium Geographic Map with Trails
│       └── investigation_centre.py# Forensic Anomaly Investigation Dossier
├── config/
│   └── config.py                  # Authoritative Thresholds, HDFS paths, and environment settings
├── preprocessing/
│   └── preprocess.py              # Ingestion and TSV normalization pipeline
├── mapreduce/
│   ├── route/                     # Job 1: Route & Delay Mapper / Reducer
│   │   ├── mapper.py
│   │   └── reducer.py
│   ├── maintenance/               # Job 2: Vehicle Maintenance Mapper / Reducer
│   │   ├── mapper.py
│   │   └── reducer.py
│   └── telemetry/                 # Job 3: GPS Speed, Fuel & Stoppage Mapper / Reducer
│       ├── mapper.py
│       └── reducer.py
├── hadoop/
│   └── hadoop_runner.py           # Remote Hadoop Streaming & HDFS execution engine
├── root_cause_analysis/
│   └── analyzer.py                # Scientific root-cause reasoning and confidence scoring
├── resolution_engine/
│   ├── database.py                # Persistent SQLite database initialization & entity parsing
│   ├── engine.py                  # Snapshot, operator approval, execution simulation & rollback
│   ├── migrate.py                 # Schema migration script
│   └── resolutions.db             # Persistent SQLite database (45,936 anomalies)
├── tests/
│   └── test_suite.py              # Automated 7-test unit and integration test suite
├── documents/
│   ├── SYSTEM_ARCHITECTURE.md     # Architectural specifications and diagrams
│   ├── DATASET_MAPPING.md         # Comprehensive data dictionary and mapping matrix
│   └── PROJECT_REPORT.md          # Complete academic project report
├── run_dashboard.bat              # One-click dashboard launcher
├── run_pipeline.bat               # One-click Hadoop pipeline runner
├── requirements.txt
└── README.md
```

---

## 🎓 Academic Integrity & Disclosures
- The VED (Vehicle Energy Dataset) contains real-world personal vehicle telemetry rather than long-haul heavy commercial trucks. It is utilized as supplementary fleet telemetry for speed, fuel, and stoppage dynamics.
- The Vehicle Maintenance dataset contains engine sensor records without individual vehicle license plates or timestamps; records are mapped deterministically via unique record identifiers.
