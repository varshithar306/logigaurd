#!/usr/bin/env python3
"""
Vehicle Maintenance Reducer
Processes records by operating band and detects:
  Category E: Vehicle Maintenance Anomaly (Multi-sensor threshold breaches & engine_condition=1)
Output format (TSV):
  AnomalyID \t Category \t EntityID \t Context \t ObservedVal \t ExpectedVal \t Severity \t Reason \t Evidence
"""
import sys

def process_maintenance_record(rec_fields):
    rec_id = rec_fields[0]
    try:
        rpm = float(rec_fields[1])
        lub_p = float(rec_fields[2])
        fuel_p = float(rec_fields[3])
        cool_p = float(rec_fields[4])
        lub_t = float(rec_fields[5])
        cool_t = float(rec_fields[6])
        condition = int(float(rec_fields[7]))
    except (ValueError, IndexError):
        return None
        
    is_anomaly = False
    reasons = []
    severities = []
    evidences = []
    
    if lub_p < 1.8:
        is_anomaly = True
        reasons.append(f"Low lubrication oil pressure ({lub_p:.2f} bar)")
        severities.append("Critical" if lub_p < 1.0 else "High")
        evidences.append(f"OilPressure={lub_p:.2f}bar (Min Safe=2.0bar)")
        
    if cool_t > 88.0:
        is_anomaly = True
        reasons.append(f"Coolant overheating ({cool_t:.1f} DegC)")
        severities.append("Critical" if cool_t > 98.0 else "High")
        evidences.append(f"CoolantTemp={cool_t:.1f} DegC (Max Safe=85 DegC)")
        
    if fuel_p > 7.5 or fuel_p < 2.5:
        is_anomaly = True
        reasons.append(f"Fuel rail pressure out-of-range ({fuel_p:.2f} bar)")
        severities.append("Medium")
        evidences.append(f"FuelPressure={fuel_p:.2f}bar (Range=3.0-6.5bar)")
        
    if condition == 1 and not is_anomaly:
        is_anomaly = True
        reasons.append("Engine diagnostic flag active (Maintenance Required)")
        severities.append("Medium")
        evidences.append("Dataset ground-truth engine_condition=1")
        
    if is_anomaly:
        overall_severity = "Critical" if "Critical" in severities else ("High" if "High" in severities else "Medium")
        anomaly_id = f"ANOM-MAINT-{rec_id}"
        obs_val = f"RPM: {rpm:.0f}, Oil: {lub_p:.2f}bar, Coolant: {cool_t:.1f} DegC"
        exp_val = "Oil: 2.5-4.5 bar, Coolant: 75-85 DegC, Condition: 0"
        reason_str = "; ".join(reasons)
        evidence_str = "; ".join(evidences) + f"; LubTemp={lub_t:.1f} DegC, CoolantP={cool_p:.2f}bar"
        
        return {
            "id": anomaly_id,
            "category": "Vehicle Maintenance",
            "entity": f"Vehicle Engine Telemetry [{rec_id}]",
            "context": f"Operating RPM: {rpm:.0f}",
            "observed": obs_val,
            "expected": exp_val,
            "severity": overall_severity,
            "reason": reason_str,
            "evidence": evidence_str
        }
    return None

def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        parts = line.split('\t')
        if len(parts) < 2:
            continue
        rec_fields = parts[1].split(',')
        if len(rec_fields) >= 8:
            anom = process_maintenance_record(rec_fields)
            if anom:
                print(f"{anom['id']}\t{anom['category']}\t{anom['entity']}\t{anom['context']}\t{anom['observed']}\t{anom['expected']}\t{anom['severity']}\t{anom['reason']}\t{anom['evidence']}")

if __name__ == "__main__":
    main()