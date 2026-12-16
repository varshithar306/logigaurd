#!/usr/bin/env python3
"""
Route & Delivery Delay Reducer
Aggregates stops by RouteID_DriverID and detects:
  Category A: Delivery Delay (ArrivedTime > LatestTime)
  Category B: Route Deviation (IndexP != IndexA or DistanceA > 1.25 * DistanceP)
Output format (TSV):
  AnomalyID \t Category \t EntityID \t Context \t ObservedVal \t ExpectedVal \t Severity \t Reason \t Evidence
"""
import sys

def process_route(route_key, stops):
    anomalies = []
    route_id, driver_id = route_key.split('_', 1) if '_' in route_key else (route_key, "Unknown")
    
    total_dist_p = 0.0
    total_dist_a = 0.0
    sequence_mismatches = 0
    delayed_stops = 0
    
    for stop in stops:
        # fields: StopID,DayOfWeek,IndexP,IndexA,ArrivedTime,EarliestTime,LatestTime,DistanceP,DistanceA,Depot,Delivery
        stop_id = stop[0]
        day = stop[1]
        try:
            index_p = int(float(stop[2]))
            index_a = int(float(stop[3]))
            arrived = float(stop[4])
            earliest = float(stop[5])
            latest = float(stop[6])
            dist_p = float(stop[7])
            dist_a = float(stop[8])
            depot = int(float(stop[9]))
            delivery = int(float(stop[10]))
        except (ValueError, IndexError):
            continue
            
        total_dist_p += dist_p
        total_dist_a += dist_a
        
        # 1. Delivery Delay Detection (Category A)
        if delivery == 1 and latest > 0 and arrived > latest:
            delay = arrived - latest
            if delay >= 15.0:
                delayed_stops += 1
                severity = "Critical" if delay >= 60.0 else ("Medium" if delay >= 30.0 else "Low")
                anomaly_id = f"ANOM-DELAY-{route_id}-{stop_id}"
                anomalies.append({
                    "id": anomaly_id,
                    "category": "Delivery Delay",
                    "entity": f"Route {route_id} / Driver {driver_id} (Stop {stop_id})",
                    "context": f"Day: {day}",
                    "observed": f"Arrived at {arrived:.1f}m (Delay +{delay:.1f}m)",
                    "expected": f"Delivery Window [{earliest:.0f}m - {latest:.0f}m]",
                    "severity": severity,
                    "reason": f"Delivery arrived {delay:.1f} minutes past scheduled cutoff time.",
                    "evidence": f"Actual Arrival={arrived:.2f}, Latest Deadline={latest:.2f}, Planned Distance={dist_p:.2f}km"
                })
                
        # Sequence mismatch tracking
        if index_p != index_a:
            sequence_mismatches += 1

    # 2. Route Deviation Detection (Category B)
    # Check total route distance bloat and order disruptions
    if total_dist_p > 0 and total_dist_a > (total_dist_p * 1.20):
        extra_dist = total_dist_a - total_dist_p
        pct_extra = (extra_dist / total_dist_p) * 100.0
        severity = "Critical" if pct_extra >= 40.0 else ("High" if pct_extra >= 25.0 else "Medium")
        anomaly_id = f"ANOM-DEV-DIST-{route_id}"
        anomalies.append({
            "id": anomaly_id,
            "category": "Route Deviation",
            "entity": f"Route {route_id} / Driver {driver_id}",
            "context": f"Stops: {len(stops)}",
            "observed": f"Actual {total_dist_a:.1f} km (+{pct_extra:.1f}%)",
            "expected": f"Planned {total_dist_p:.1f} km",
            "severity": severity,
            "reason": f"Vehicle covered {extra_dist:.1f} km ({pct_extra:.1f}%) extra mileage compared to planned routing.",
            "evidence": f"Total DistA={total_dist_a:.2f}km vs DistP={total_dist_p:.2f}km; Sequence Mismatches={sequence_mismatches}"
        })
    elif sequence_mismatches >= 2:
        anomaly_id = f"ANOM-DEV-SEQ-{route_id}"
        anomalies.append({
            "id": anomaly_id,
            "category": "Route Deviation",
            "entity": f"Route {route_id} / Driver {driver_id}",
            "context": f"Stops: {len(stops)}",
            "observed": f"{sequence_mismatches} stops served out-of-order",
            "expected": "Sequential stop execution (IndexP == IndexA)",
            "severity": "Medium" if sequence_mismatches >= 4 else "Low",
            "reason": f"Driver altered stop execution order for {sequence_mismatches} stops along route.",
            "evidence": f"Planned sequence deviated at {sequence_mismatches} locations. Total DistA={total_dist_a:.2f}km vs DistP={total_dist_p:.2f}km"
        })

    for a in anomalies:
        print(f"{a['id']}\t{a['category']}\t{a['entity']}\t{a['context']}\t{a['observed']}\t{a['expected']}\t{a['severity']}\t{a['reason']}\t{a['evidence']}")

def main():
    current_key = None
    current_stops = []
    
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        parts = line.split('\t')
        if len(parts) < 2:
            continue
            
        key, val = parts[0], parts[1]
        stop_fields = val.split(',')
        
        if current_key == key:
            current_stops.append(stop_fields)
        else:
            if current_key is not None:
                process_route(current_key, current_stops)
            current_key = key
            current_stops = [stop_fields]
            
    if current_key is not None and current_stops:
        process_route(current_key, current_stops)

if __name__ == "__main__":
    main()