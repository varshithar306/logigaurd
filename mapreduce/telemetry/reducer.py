#!/usr/bin/env python3
"""
GPS Telemetry Reducer
Processes continuous vehicle trip time-series to detect:
  Category C: Abnormal Vehicle Speed (Overspeeding & Harsh Delta)
  Category D: Fuel Consumption Anomaly (Excessive Burn Rate & Idle Waste)
  Category F: Unexpected Stoppage (Prolonged Zero-Speed Mid-Trip)
Output format (TSV):
  AnomalyID \t Category \t EntityID \t Context \t ObservedVal \t ExpectedVal \t Severity \t Reason \t Evidence
"""
import sys

def process_trip(trip_key, records):
    if not records:
        return
        
    parts = trip_key.split('_', 1)
    veh_id = parts[0] if len(parts) > 0 else "Unknown"
    trip_id = parts[1] if len(parts) > 1 else "Unknown"
    
    # Sort records by timestamp: [TimestampMs, Lat, Lon, Speed, MAF, FuelRate, RPM]
    parsed = []
    for r in records:
        try:
            t_ms = float(r[0])
            lat = float(r[1])
            lon = float(r[2])
            speed = float(r[3])
            maf = float(r[4])
            fuel_rate = float(r[5])
            rpm = float(r[6])
            parsed.append((t_ms, lat, lon, speed, maf, fuel_rate, rpm))
        except (ValueError, IndexError):
            continue
            
    parsed.sort(key=lambda x: x[0])
    if len(parsed) < 2:
        return

    anomalies = []
    
    # Track statistics
    max_speed = 0.0
    max_speed_rec = None
    harsh_events = 0
    max_fuel_rate = 0.0
    max_fuel_rec = None
    
    # Stoppage state tracker
    stoppage_start = None
    stoppage_start_pos = None
    stoppage_rpm = 0.0
    has_moved = False
    
    for i in range(len(parsed)):
        t_ms, lat, lon, speed, maf, fuel_rate, rpm = parsed[i]
        
        if speed > 5.0:
            has_moved = True
            
        # 1. Abnormal Speed Tracking
        if speed > max_speed:
            max_speed = speed
            max_speed_rec = parsed[i]
            
        if i > 0:
            prev_t, _, _, prev_speed, _, _, _ = parsed[i - 1]
            dt_sec = (t_ms - prev_t) / 1000.0
            if 0.5 <= dt_sec <= 3.0:
                delta_v = abs(speed - prev_speed)
                if delta_v >= 25.0: # harsh acceleration / braking
                    harsh_events += 1
                    
        # 2. Fuel Consumption Tracking
        if fuel_rate > max_fuel_rate:
            max_fuel_rate = fuel_rate
            max_fuel_rec = parsed[i]
            
        # 3. Unexpected Stoppage Tracking
        if speed == 0.0 and has_moved and rpm > 400.0:
            if stoppage_start is None:
                stoppage_start = t_ms
                stoppage_start_pos = (lat, lon)
                stoppage_rpm = rpm
        else:
            if stoppage_start is not None:
                duration_sec = (t_ms - stoppage_start) / 1000.0
                if duration_sec >= 180.0: # stopped >= 3 minutes
                    dur_min = duration_sec / 60.0
                    sev = "Critical" if dur_min >= 10.0 else ("High" if dur_min >= 5.0 else "Medium")
                    anom_id = f"ANOM-STOP-{veh_id}-{trip_id}-{int(stoppage_start)}"
                    anomalies.append({
                        "id": anom_id,
                        "category": "Unexpected Stoppage",
                        "entity": f"Vehicle {veh_id} (Trip {trip_id})",
                        "context": f"GPS: ({stoppage_start_pos[0]:.4f}, {stoppage_start_pos[1]:.4f})",
                        "observed": f"Vehicle halted for {dur_min:.1f} mins with engine idling",
                        "expected": "Continuous movement or scheduled terminal stop",
                        "severity": sev,
                        "reason": f"Prolonged unscheduled mid-trip stoppage ({dur_min:.1f} min) with engine running at ~{stoppage_rpm:.0f} RPM.",
                        "evidence": f"Zero speed from {stoppage_start/1000.0:.0f}s to {t_ms/1000.0:.0f}s; Idle RPM={stoppage_rpm:.0f}"
                    })
                stoppage_start = None

    # Emit Speed Anomaly if max_speed breached limit
    if max_speed >= 105.0:
        sev = "Critical" if max_speed >= 125.0 else "High"
        anom_id = f"ANOM-SPEED-{veh_id}-{trip_id}"
        anomalies.append({
            "id": anom_id,
            "category": "Abnormal Speed",
            "entity": f"Vehicle {veh_id} (Trip {trip_id})",
            "context": f"Max Speed recorded at GPS ({max_speed_rec[1]:.4f}, {max_speed_rec[2]:.4f})",
            "observed": f"{max_speed:.1f} km/h (Limit: 100.0 km/h)",
            "expected": "<= 100.0 km/h (Fleet speed limit)",
            "severity": sev,
            "reason": f"Vehicle exceeded maximum allowable speed threshold, reaching {max_speed:.1f} km/h.",
            "evidence": f"Peak Speed={max_speed:.1f}km/h; Harsh Acceleration/Braking Events={harsh_events}"
        })
        
    # Emit Fuel Consumption Anomaly if fuel rate was excessive
    if max_fuel_rate >= 18.0:
        sev = "High" if max_fuel_rate >= 24.0 else "Medium"
        anom_id = f"ANOM-FUEL-{veh_id}-{trip_id}"
        anomalies.append({
            "id": anom_id,
            "category": "Fuel Consumption",
            "entity": f"Vehicle {veh_id} (Trip {trip_id})",
            "context": f"Fuel Spike at Speed {max_fuel_rec[3]:.1f} km/h",
            "observed": f"Peak {max_fuel_rate:.1f} L/hr (Normal: < 15.0 L/hr)",
            "expected": "< 15.0 L/hr (Standard operating consumption)",
            "severity": sev,
            "reason": f"Unusually high fuel consumption spike ({max_fuel_rate:.1f} L/hr) detected.",
            "evidence": f"Peak Fuel Rate={max_fuel_rate:.2f}L/hr at RPM={max_fuel_rec[6]:.0f}, MAF={max_fuel_rec[4]:.1f}g/s"
        })

    for a in anomalies:
        print(f"{a['id']}\t{a['category']}\t{a['entity']}\t{a['context']}\t{a['observed']}\t{a['expected']}\t{a['severity']}\t{a['reason']}\t{a['evidence']}")

def main():
    current_key = None
    current_records = []
    
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        parts = line.split('\t')
        if len(parts) < 2:
            continue
        key, val = parts[0], parts[1]
        fields = val.split(',')
        
        if current_key == key:
            current_records.append(fields)
        else:
            if current_key is not None:
                process_trip(current_key, current_records)
            current_key = key
            current_records = [fields]
            
    if current_key is not None and current_records:
        process_trip(current_key, current_records)

if __name__ == "__main__":
    main()