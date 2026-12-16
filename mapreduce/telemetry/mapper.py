#!/usr/bin/env python3
"""
GPS Telemetry Mapper
Input: TSV with:
  VehId, Trip, TimestampMs, Latitude, Longitude, SpeedKmh, MAF, FuelRateLph, RPM
Output:
  Key: VehId_Trip
  Value: TimestampMs,Latitude,Longitude,SpeedKmh,MAF,FuelRateLph,RPM
"""
import sys

def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        parts = line.split('\t')
        if len(parts) < 9:
            continue
        veh_id = parts[0]
        trip_id = parts[1]
        key = f"{veh_id}_{trip_id}"
        val = ",".join(parts[2:])
        print(f"{key}\t{val}")

if __name__ == "__main__":
    main()