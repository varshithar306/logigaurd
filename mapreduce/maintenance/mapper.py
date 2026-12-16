#!/usr/bin/env python3
"""
Vehicle Maintenance Mapper
Input: TSV with:
  RecordID, engine_rpm, lub_oil_pressure, fuel_pressure, coolant_pressure, lub_oil_temp, coolant_temp, engine_condition
Output:
  Key: RPM_Cluster (groups records by engine operational band)
  Value: RecordID,engine_rpm,lub_oil_pressure,fuel_pressure,coolant_pressure,lub_oil_temp,coolant_temp,engine_condition
"""
import sys

def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        parts = line.split('\t')
        if len(parts) < 8:
            continue
            
        rec_id = parts[0]
        try:
            rpm = float(parts[1])
        except ValueError:
            continue
            
        # Cluster key by operating speed band (e.g. Idle, Low, Mid, High)
        if rpm < 600:
            cluster = "RPM_IDLE"
        elif rpm < 1000:
            cluster = "RPM_LOW_CRUISE"
        elif rpm < 1500:
            cluster = "RPM_MID_BAND"
        else:
            cluster = "RPM_HIGH_STRESS"
            
        print(f"{cluster}\t{','.join(parts)}")

if __name__ == "__main__":
    main()