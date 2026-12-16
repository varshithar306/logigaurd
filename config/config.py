import os

# Base paths
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATASETS_DIR = os.path.join(BASE_DIR, "datasets")
PROCESSED_DIR = os.path.join(BASE_DIR, "processed data")
DATABASE_PATH = os.path.join(BASE_DIR, "resolution_engine", "resolutions.db")

# Raw Dataset paths
ROUTE_DEV_PATH = os.path.join(DATASETS_DIR, "route deviation", "route deviation.xlsx")
VEHICLE_MAINT_PATH = os.path.join(DATASETS_DIR, "vehicle maintaince", "vehicle maintaince.csv")
GPS_SPEED_DIR_1 = os.path.join(DATASETS_DIR, "vehicle speed", "gps speed 1")
GPS_SPEED_DIR_2 = os.path.join(DATASETS_DIR, "vehicle speed", "gps speed 2")

# Processed TSV paths (for Hadoop MapReduce streaming)
PROCESSED_ROUTE_TSV = os.path.join(PROCESSED_DIR, "route_clean.tsv")
PROCESSED_MAINT_TSV = os.path.join(PROCESSED_DIR, "maintenance_clean.tsv")
PROCESSED_GPS_TSV = os.path.join(PROCESSED_DIR, "gps_clean.tsv")

# Hadoop & VM Configuration
VM_HOST = "127.0.0.1"
VM_PORT = 2222
VM_USER = "varshithar306"
VM_SSH_KEY = os.path.expanduser("~/.ssh/id_ed25519")
VM_MOUNT_DIR = "/mnt/bdtdataset"
HADOOP_HOME = "/home/varshithar306/hadoop-3.4.3"
HADOOP_STREAMING_JAR = "/home/varshithar306/hadoop-3.4.3/share/hadoop/tools/lib/hadoop-streaming-3.4.3.jar"

# HDFS Workspace Directories
HDFS_INPUT_DIR = "/bdtdataset/input"
HDFS_OUTPUT_DIR = "/bdtdataset/output"
HDFS_ROUTE_OUT = "/bdtdataset/output/route_results"
HDFS_MAINT_OUT = "/bdtdataset/output/maint_results"
HDFS_GPS_OUT = "/bdtdataset/output/gps_results"

# Authoritative Operational Anomaly Thresholds (Unified across Hadoop & Dashboard)
THRESHOLDS = {
    # Anomaly A: Delivery Delay
    "delay_minor_minutes": 15.0,
    "delay_critical_minutes": 60.0,
    
    # Anomaly B: Route Deviation
    "distance_deviation_ratio": 1.20,     # Actual distance > 1.20x Planned
    "sequence_mismatch_penalty": 1.0,     # IndexP != IndexA
    
    # Anomaly C: Abnormal Speed (km/h)
    "speed_fleet_limit": 100.0,           # Standard fleet safety speed limit
    "speed_critical_limit": 125.0,        # Severe high-risk speed threshold
    "harsh_acceleration_delta": 25.0,     # km/h velocity delta within short interval
    
    # Anomaly D: Fuel Consumption (L/hr)
    "fuel_rate_spike_lph": 18.0,          # Liters/hr consumption spike threshold
    "fuel_rate_idle_lph": 3.0,            # Liters/hr stationary idling consumption waste
    
    # Anomaly E: Vehicle Maintenance Sensor Limits
    "lub_oil_pressure_min": 1.8,          # Bar (Normal: 2.5 - 4.5)
    "lub_oil_pressure_critical": 1.0,     # Bar (Critical drop)
    "coolant_temp_warning": 88.0,         # Deg C (Warning threshold)
    "coolant_temp_critical": 98.0,        # Deg C (Critical overheat)
    "fuel_pressure_min": 2.5,             # Bar
    "fuel_pressure_max": 7.5,             # Bar
    
    # Anomaly F: Unexpected Stoppage
    "stoppage_min_duration_sec": 180.0,   # >= 3 minutes stopped mid-trip with engine on
    "stoppage_critical_duration_sec": 600.0 # >= 10 minutes breakdown suspect
}

# Geographic Defaults for Fleet Map (Ann Arbor / Detroit Metro Area - VED Telemetry)
MAP_DEFAULTS = {
    "center_lat": 42.2775,
    "center_lon": -83.7382,
    "default_zoom": 12
}