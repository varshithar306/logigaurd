#!/usr/bin/env python3
"""
Route & Delivery Delay Mapper
Input: TSV format with columns:
  RouteID, DriverID, StopID, DayOfWeek, IndexP, IndexA, ArrivedTime, EarliestTime, LatestTime, DistanceP, DistanceA, Depot, Delivery
Output:
  Key: RouteID_DriverID
  Value: StopID,DayOfWeek,IndexP,IndexA,ArrivedTime,EarliestTime,LatestTime,DistanceP,DistanceA,Depot,Delivery
"""
import sys

def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        parts = line.split('\t')
        if len(parts) < 13:
            continue
        route_id = parts[0]
        driver_id = parts[1]
        key = f"{route_id}_{driver_id}"
        val = ",".join(parts[2:])
        print(f"{key}\t{val}")

if __name__ == "__main__":
    main()