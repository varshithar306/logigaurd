import os
import sys
import pandas as pd
import numpy as np

# Add project root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from config import config

def preprocess_route_data(limit_rows=None):
    """
    Ingests and cleans route deviation dataset.
    Columns: RouteID, DriverID, StopID, DayOfWeek, IndexP, IndexA, ArrivedTime, EarliestTime, LatestTime, DistanceP, DistanceA, Depot, Delivery
    """
    print("[Preprocessing] Processing route deviation dataset...")
    if not os.path.exists(config.ROUTE_DEV_PATH):
        raise FileNotFoundError(f"Route dataset not found: {config.ROUTE_DEV_PATH}")
    
    xl = pd.ExcelFile(config.ROUTE_DEV_PATH)
    df = xl.parse(xl.sheet_names[0], nrows=limit_rows)
    
    # Standardize column names
    col_mapping = {
        'Route ID': 'RouteID',
        'Driver ID': 'DriverID',
        'Stop ID': 'StopID',
        'Day of Week': 'DayOfWeek',
        'IndexP': 'IndexP',
        'IndexA': 'IndexA',
        'Arrived Time': 'ArrivedTime',
        'Earliest Time': 'EarliestTime',
        'Latest Time': 'LatestTime',
        'DistanceP': 'DistanceP',
        'DistanceA': 'DistanceA',
        'Depot': 'Depot',
        'Delivery': 'Delivery'
    }
    
    df_selected = df[[c for c in col_mapping.keys() if c in df.columns]].rename(columns=col_mapping)
    df_selected.fillna(0, inplace=True)
    
    # Save clean TSV for MapReduce
    df_selected.to_csv(config.PROCESSED_ROUTE_TSV, sep="\t", index=False, header=False)
    print(f"[Preprocessing] Wrote {len(df_selected)} route records to {config.PROCESSED_ROUTE_TSV}")
    return df_selected

def preprocess_maintenance_data(limit_rows=None):
    """
    Ingests and cleans vehicle maintenance dataset.
    Columns: RecordID, engine_rpm, lub_oil_pressure, fuel_pressure, coolant_pressure, lub_oil_temp, coolant_temp, engine_condition
    """
    print("[Preprocessing] Processing vehicle maintenance dataset...")
    if not os.path.exists(config.VEHICLE_MAINT_PATH):
        raise FileNotFoundError(f"Maintenance dataset not found: {config.VEHICLE_MAINT_PATH}")
    
    df = pd.read_csv(config.VEHICLE_MAINT_PATH, nrows=limit_rows)
    df.insert(0, 'RecordID', [f"REC_{i+1:05d}" for i in range(len(df))])
    df.fillna(0, inplace=True)
    
    df.to_csv(config.PROCESSED_MAINT_TSV, sep="\t", index=False, header=False)
    print(f"[Preprocessing] Wrote {len(df)} maintenance records to {config.PROCESSED_MAINT_TSV}")
    return df

def preprocess_gps_telemetry(max_records=150000):
    """
    Ingests and cleans GPS telemetry from VED weekly files.
    Calculates derived fuel rate from MAF where direct Fuel Rate is missing.
    Columns: VehId, Trip, TimestampMs, Latitude, Longitude, SpeedKmh, MAF, FuelRateLph, RPM
    """
    print(f"[Preprocessing] Processing GPS speed & telemetry dataset (max {max_records} rows)...")
    sample_file = os.path.join(config.GPS_SPEED_DIR_1, "VED_171101_week.csv")
    if not os.path.exists(sample_file):
        raise FileNotFoundError(f"GPS file not found: {sample_file}")
    
    # Read chunked to prevent memory spikes
    df = pd.read_csv(sample_file, nrows=max_records)
    
    # Rename columns safely
    rename_cols = {
        'VehId': 'VehId',
        'Trip': 'Trip',
        'Timestamp(ms)': 'TimestampMs',
        'Latitude[deg]': 'Latitude',
        'Longitude[deg]': 'Longitude',
        'Vehicle Speed[km/h]': 'SpeedKmh',
        'MAF[g/sec]': 'MAF',
        'Fuel Rate[L/hr]': 'FuelRateLph',
        'Engine RPM[RPM]': 'RPM'
    }
    
    df_clean = pd.DataFrame()
    for raw_col, clean_col in rename_cols.items():
        if raw_col in df.columns:
            df_clean[clean_col] = df[raw_col]
        else:
            df_clean[clean_col] = 0.0
            
    # Compute Fuel Rate via MAF: Fuel Rate (L/hr) = (MAF / 14.7) * 3600 / 740 = MAF * 0.3312
    # If direct FuelRateLph is NaN or zero, use MAF conversion
    maf_derived_fuel = df_clean['MAF'].fillna(0) * 0.3312
    df_clean['FuelRateLph'] = np.where(
        (df_clean['FuelRateLph'].isnull()) | (df_clean['FuelRateLph'] <= 0),
        maf_derived_fuel,
        df_clean['FuelRateLph']
    )
    
    df_clean.fillna(0, inplace=True)
    
    # Sort by VehId, Trip, TimestampMs for proper time series sequencing
    df_clean.sort_values(by=['VehId', 'Trip', 'TimestampMs'], inplace=True)
    
    df_clean.to_csv(config.PROCESSED_GPS_TSV, sep="\t", index=False, header=False)
    print(f"[Preprocessing] Wrote {len(df_clean)} GPS records to {config.PROCESSED_GPS_TSV}")
    return df_clean

def run_all_preprocessing():
    os.makedirs(config.PROCESSED_DIR, exist_ok=True)
    preprocess_route_data()
    preprocess_maintenance_data()
    preprocess_gps_telemetry()
    print("[Preprocessing] All datasets successfully preprocessed and ready for Hadoop MapReduce!")

if __name__ == "__main__":
    run_all_preprocessing()