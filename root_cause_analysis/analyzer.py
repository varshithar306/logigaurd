"""
Root-Cause Analysis Engine
Analyzes detected anomalies and pairs them with:
  1. Evidence-backed possible causes (distinguishing hypothesis vs observed fact)
  2. Confidence / evidence strength scoring (High, Medium, Low)
  3. Actionable, realistic corrective action recommendations
"""

def analyze_anomaly(anomaly):
    cat = anomaly.get("category", "")
    reason = anomaly.get("reason", "")
    evidence = anomaly.get("evidence", "")
    observed = anomaly.get("observed", "")
    severity = anomaly.get("severity", "Medium")
    
    analysis = {
        "possible_causes": [],
        "evidence_strength": "Medium",
        "scientific_rationale": "",
        "recommended_actions": []
    }
    
    if cat == "Delivery Delay":
        analysis["possible_causes"] = [
            "Severe urban traffic congestion or roadwork along corridor",
            "Consignee dock congestion or protracted unloading at earlier stops",
            "Unrealistic initial dispatch schedule windows"
        ]
        analysis["evidence_strength"] = "High" if "Critical" in severity else "Medium"
        analysis["scientific_rationale"] = (
            "Actual delivery arrival timestamp significantly exceeded the agreed delivery window cutoff. "
            "Data demonstrates sequence execution occurred, indicating operational delay rather than trip abandonment."
        )
        analysis["recommended_actions"] = [
            "Approve dynamic schedule adjustment & notify recipient of revised ETA",
            "Reassign downstream time-critical stops to standby nearby courier",
            "Flag dispatch planner to widen delivery window for this route profile"
        ]
        
    elif cat == "Route Deviation":
        if "extra mileage" in reason:
            analysis["possible_causes"] = [
                "Driver navigating around road closures, detours, or accidents",
                "Unplanned secondary stops or route navigation error",
                "Sub-optimal manual routing diverging from algorithmic path"
            ]
            analysis["evidence_strength"] = "High"
            analysis["scientific_rationale"] = (
                "Cumulative actual road distance traveled substantially exceeded planned Euclidean/network distance. "
                "Mileage expansion increases fuel expenditure and wear."
            )
            analysis["recommended_actions"] = [
                "Issue route recalculation & push turn-by-turn guidance to in-cab terminal",
                "Request driver verification for reason behind detour",
                "Update routing algorithm road impedance weights for this segment"
            ]
        else:
            analysis["possible_causes"] = [
                "Driver optimizing local sequencing based on real-time traffic visibility",
                "Customer time-window request prioritized out of scheduled order",
                "Driver personal preference or navigational disorientation"
            ]
            analysis["evidence_strength"] = "Medium"
            analysis["scientific_rationale"] = (
                "Delivery stops were serviced out of planned mathematical sequence (IndexP != IndexA). "
                "While sequence was altered, stops were completed."
            )
            analysis["recommended_actions"] = [
                "Review driver stop sequence rearrangement log",
                "Incorporate driver local knowledge into master routing sequence",
                "Authorize altered sequence if deliveries remained on time"
            ]
            
    elif cat == "Abnormal Speed":
        analysis["possible_causes"] = [
            "Driver speeding on downhill or open highway gradient",
            "Aggressive overtaking maneuver or schedule catch-up pressure",
            "Potential GPS velocity sensor jitter (disclosed if single-point spike)"
        ]
        analysis["evidence_strength"] = "High" if "Harsh" in evidence or "Critical" in severity else "Medium"
        analysis["scientific_rationale"] = (
            "Telemetry records vehicle speed breaching the fleet regulatory limit. "
            "Speeding elevates collision hazard and accelerates tire and brake degradation."
        )
        analysis["recommended_actions"] = [
            "Issue immediate in-cab audio speed limit compliance alert",
            "Schedule driver safety debrief & assign defensive driving module",
            "Calibrate engine governor limit to enforce 100 km/h cap"
        ]
        
    elif cat == "Fuel Consumption":
        analysis["possible_causes"] = [
            "Aggressive acceleration, high engine RPM, or sustained high vehicle load",
            "Steep incline climb requiring maximum throttle input",
            "Mechanical deficiency: clogged air filter, faulty oxygen sensor, or fuel injector leak"
        ]
        analysis["evidence_strength"] = "Medium"
        analysis["scientific_rationale"] = (
            "Mass Air Flow (MAF) sensor and derived fuel rate indicate instantaneous fuel draw exceeding normal operating baseline. "
            "Note: High fuel consumption reflects engine combustion rate, not confirmed fuel theft."
        )
        analysis["recommended_actions"] = [
            "Dispatch automated fuel-system and injector diagnostic request",
            "Review elevation profile and payload weight for this trip segment",
            "Instruct driver to engage eco-driving mode and avoid sudden throttle surges"
        ]
        
    elif cat == "Vehicle Maintenance":
        if "Low lubrication" in reason:
            analysis["possible_causes"] = [
                "Lubrication oil pump failure or oil level critical depletion",
                "Oil filter blockage or severe viscosity breakdown",
                "Oil pressure sensor or sending unit failure"
            ]
            analysis["evidence_strength"] = "High"
            analysis["recommended_actions"] = [
                "Issue urgent work order: Lubrication system inspection & oil level check",
                "Flag vehicle for mandatory depot inspection before next dispatch",
                "Instruct operator to safely pull over if low oil warning persists"
            ]
        elif "Coolant" in reason:
            analysis["possible_causes"] = [
                "Radiator blockage, coolant leak, or low coolant reservoir",
                "Thermostat stuck in closed position or water pump belt slippage",
                "Severe engine load causing thermal saturation"
            ]
            analysis["evidence_strength"] = "High"
            analysis["recommended_actions"] = [
                "Issue urgent work order: Cooling system flush & radiator inspection",
                "Restrict vehicle to light-duty routes until thermal diagnostic clears",
                "Verify coolant temperature sensor calibration"
            ]
        else:
            analysis["possible_causes"] = [
                "Fuel rail pressure regulator or fuel pump degradation",
                "Multi-system engine stress registered by onboard diagnostic controller",
                "Scheduled maintenance interval exceeded"
            ]
            analysis["evidence_strength"] = "Medium"
            analysis["recommended_actions"] = [
                "Generate comprehensive vehicle maintenance work order",
                "Perform full scan of Engine Control Unit (ECU) error codes",
                "Rotate vehicle into depot maintenance bay"
            ]
        analysis["scientific_rationale"] = (
            "Telemetry measurements from engine sensors breached manufacturer safe operational thresholds. "
            "Corroborated by dataset diagnostic condition flag."
        )
        
    elif cat == "Unexpected Stoppage":
        analysis["possible_causes"] = [
            "Severe traffic bottleneck, rail crossing, or police checkpoint",
            "Driver unauthorized break, extended personal stop, or driver fatigue",
            "Minor mechanical breakdown or vehicle distress (engine kept idling for A/C/heat)"
        ]
        analysis["evidence_strength"] = "High" if "Critical" in severity else "Medium"
        analysis["scientific_rationale"] = (
            "Vehicle speed remained at zero for prolonged duration mid-trip while engine RPM confirmed engine remained running. "
            "Location is distant from scheduled customer addresses."
        )
        analysis["recommended_actions"] = [
            "Initiate fleet controller voice dispatch check-in with vehicle driver",
            "Request roadside status verification or assistance dispatch",
            "Record verified delay reason in operational dispatch log"
        ]
        
    return analysis