import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import sqlite3
import re
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from config import config
from resolution_engine.database import get_connection
from root_cause_analysis.analyzer import analyze_anomaly

def render_investigation_centre():
    st.markdown("""
    <div class="logi-section-head">
        <div>
            <div class="logi-section-title">
                <span style="color: #10B981;">🔍</span> Operational Investigation Centre
            </div>
            <div class="logi-section-sub">
                Deep-dive forensic dossier, telemetric threshold envelope, and root-cause intelligence
            </div>
        </div>
        <div style="display: flex; gap: 10px; align-items: center;">
            <span class="pulse-dot"></span>
            <span style="font-size: 0.74rem; color: #6EE7B7; font-family: var(--font-mono); font-weight: 600; letter-spacing: 0.05em;">FORENSIC DOSSIER ENGINE</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    conn = get_connection()
    df_all = pd.read_sql_query('''
        SELECT anomaly_id, category, severity 
        FROM anomalies 
        ORDER BY rowid DESC 
        LIMIT 300
    ''', conn)

    # Ensure pre-selected anomaly is present in options even if outside recent window
    preselected = st.session_state.get("selected_anomaly_id")
    if preselected and preselected not in df_all["anomaly_id"].values:
        df_target = pd.read_sql_query(
            "SELECT anomaly_id, category, severity FROM anomalies WHERE anomaly_id = ?",
            conn, params=(preselected,)
        )
        if not df_target.empty:
            df_all = pd.concat([df_target, df_all], ignore_index=True)

    conn.close()

    if df_all.empty:
        st.warning("No anomalies found in database.")
        return

    # Anomaly Selector Dropdown with O(1) label formatting
    options_list = df_all["anomaly_id"].tolist()
    label_dict = dict(zip(df_all["anomaly_id"], df_all["category"] + " (" + df_all["severity"] + ")"))

    # Synchronize selector with selected_anomaly_id if present and valid
    if "selected_anomaly_id" in st.session_state and st.session_state["selected_anomaly_id"] in options_list:
        st.session_state["inv_selected_anomaly_id"] = st.session_state["selected_anomaly_id"]
    elif "inv_selected_anomaly_id" not in st.session_state or st.session_state["inv_selected_anomaly_id"] not in options_list:
        st.session_state["inv_selected_anomaly_id"] = options_list[0] if options_list else None

    col_sel, col_stat = st.columns([3, 1.15])
    with col_sel:
        selected_id = st.selectbox(
            "Select Anomaly ID to Investigate:",
            options_list,
            key="inv_selected_anomaly_id",
            format_func=lambda x: f"{x} — {label_dict.get(x, '')}"
        )
        st.session_state["selected_anomaly_id"] = selected_id

    # Fetch full record for selected anomaly
    conn = get_connection()
    row_df = pd.read_sql_query("SELECT * FROM anomalies WHERE anomaly_id = ?", conn, params=(selected_id,))
    conn.close()

    if row_df.empty:
        st.error(f"❌ Incident Record Not Found: Anomaly ID `{selected_id}` does not exist in the operational database.")
        st.info("Please choose a valid anomaly from the dropdown selector above.")
        return

    row = row_df.iloc[0]

    with col_stat:
        status = row["status"]
        if status == "Resolved":
            stat_html = '<span class="badge-resolved" style="font-size: 0.78rem; padding: 8px 14px; display: inline-block; width: 100%; text-align: center;">✅ STATUS: RESOLVED</span>'
        elif status == "Mitigated":
            stat_html = '<span class="badge-mitigated" style="font-size: 0.78rem; padding: 8px 14px; display: inline-block; width: 100%; text-align: center;">🛡️ STATUS: MITIGATED</span>'
        elif status == "Under Investigation":
            stat_html = '<span class="badge-investigating" style="font-size: 0.78rem; padding: 8px 14px; display: inline-block; width: 100%; text-align: center;">🔎 INVESTIGATION ACTIVE</span>'
        else:
            stat_html = '<span class="badge-critical" style="font-size: 0.78rem; padding: 8px 14px; display: inline-block; width: 100%; text-align: center;">🚨 UNRESOLVED ALERT</span>'
        st.markdown(f"<div style='margin-top: 26px;'>{stat_html}</div>", unsafe_allow_html=True)

    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

    # Analysis & RCA
    rca = analyze_anomaly(row.to_dict())
    cat = row["category"]
    sev = row["severity"]
    sev_badge = "badge-critical" if sev == "Critical" else ("badge-high" if sev == "High" else ("badge-medium" if sev == "Medium" else "badge-low"))

    # Dual-Panel Layout
    col_main, col_side = st.columns([1.6, 1.2])

    # ==========================================
    # LEFT PANEL: FORENSIC EVIDENCE & METRICS
    # ==========================================
    with col_main:
        if row["veh_id"]:
            entity_sub = f"Veh #{row['veh_id']} &bull; Trip {row['trip_id']}"
        elif row["route_id"]:
            entity_sub = f"Route {row['route_id']} &bull; Driver {row['driver_id']}"
        else:
            entity_sub = "Record-level engine sensor batch"

        st.markdown(f"""
        <div class="logi-glass-card">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
                <div style="font-size: 0.94rem; font-weight: 700; color: #F8FAFC;">📋 Incident Identification &amp; Entity Metadata</div>
                <span class="{sev_badge}">{sev.upper()} SEVERITY</span>
            </div>
            <div class="meta-grid">
                <div class="meta-item">
                    <div class="meta-label">Anomaly ID</div>
                    <div class="meta-val-mono">{row['anomaly_id']}</div>
                </div>
                <div class="meta-item">
                    <div class="meta-label">Operational Category</div>
                    <div class="meta-val">{cat}</div>
                </div>
                <div class="meta-item">
                    <div class="meta-label">Detection Engine</div>
                    <div class="meta-val-mono">Hadoop 3.4.3 MapReduce</div>
                </div>
                <div class="meta-item">
                    <div class="meta-label">Affected Entity</div>
                    <div class="meta-val">{row['entity_id']}</div>
                </div>
                <div class="meta-item">
                    <div class="meta-label">Vehicle / Route Binding</div>
                    <div class="meta-val-mono">{entity_sub}</div>
                </div>
                <div class="meta-item">
                    <div class="meta-label">Logged Timestamp</div>
                    <div class="meta-val-mono">{row['created_at']}</div>
                </div>
            </div>
            <div class="incident-meta-chip" style="width: 100%; justify-content: flex-start; padding: 6px 10px;">
                📍 <b style="color:#CBD5E1;">Operating Context:</b>&nbsp; {row['context']}
            </div>
        </div>
        """, unsafe_allow_html=True)

        # Telemetric Evidence & Readings
        reason_cls = "critical" if sev == "Critical" else ("high" if sev == "High" else "")
        st.markdown(f"""
        <div class="logi-glass-card">
            <div style="font-size: 0.94rem; font-weight: 700; color: #F8FAFC; margin-bottom: 10px;">🔬 Telemetric Evidence &amp; Sensor Readings</div>
            <div class="incident-reason-box {reason_cls}" style="font-size: 0.85rem; margin-bottom: 14px;">
                <b style="color: #FCA5A5;">⚠️ Primary Detection Reason:</b> {row['reason']}
            </div>
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-bottom: 12px;">
                <div class="compare-box" style="border-color: rgba(239, 68, 68, 0.35);">
                    <div class="meta-label">Observed Reading</div>
                    <div style="font-size: 1.15rem; font-weight: 800; color: #FCA5A5; font-family: var(--font-mono);">{row['observed_val']}</div>
                </div>
                <div class="compare-box" style="border-color: rgba(16, 185, 129, 0.35);">
                    <div class="meta-label">Expected Safe Benchmark</div>
                    <div style="font-size: 1.15rem; font-weight: 800; color: #6EE7B7; font-family: var(--font-mono);">{row['expected_val']}</div>
                </div>
            </div>
            <div style="font-family: var(--font-mono); font-size: 0.76rem; color: #94A3B8; background: rgba(8, 13, 11, 0.7); padding: 8px 12px; border-radius: 6px; border: 1px solid rgba(255,255,255,0.06);">
                <b style="color: #6EE7B7;">Corroborating Sensor Stream:</b> {row['evidence']}
            </div>
        </div>
        """, unsafe_allow_html=True)

        # Interactive Visual Gauge / Metric Comparison
        num_match = re.search(r'(\d+\.?\d*)', row['observed_val'])
        exp_match = re.search(r'(\d+\.?\d*)', row['expected_val'])

        if num_match and exp_match:
            obs_num = float(num_match.group(1))
            exp_num = float(exp_match.group(1))

            st.markdown("""
            <div style="font-size: 0.88rem; font-weight: 700; color: #F8FAFC; margin-bottom: 6px;">
                📊 Sensor Violation Envelope
            </div>
            """, unsafe_allow_html=True)

            fig = go.Figure()
            fig.add_trace(go.Bar(
                name="Safe Threshold Benchmark",
                x=["Parameter Threshold"],
                y=[exp_num],
                marker_color="#10B981",
                text=[f"Safe: {exp_num}"],
                textposition="auto",
                textfont=dict(color="#FFFFFF", family="JetBrains Mono")
            ))
            fig.add_trace(go.Bar(
                name="Observed Violation",
                x=["Parameter Threshold"],
                y=[obs_num],
                marker_color="#EF4444" if sev in ["Critical", "High"] else "#F59E0B",
                text=[f"Observed: {obs_num}"],
                textposition="auto",
                textfont=dict(color="#FFFFFF", family="JetBrains Mono")
            ))
            fig.update_layout(
                barmode="group",
                height=240,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Plus Jakarta Sans", color="#94A3B8", size=11),
                margin=dict(t=24, b=16, l=10, r=10),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(color="#CBD5E1")),
                xaxis=dict(gridcolor="rgba(16, 185, 129, 0.06)", tickfont=dict(color="#CBD5E1")),
                yaxis=dict(gridcolor="rgba(16, 185, 129, 0.08)", tickfont=dict(color="#64748B"))
            )
            st.plotly_chart(fig, use_container_width=True)

        # Operational Impact Assessment
        impact_map = {
            "Delivery Delay": (
                "SLA Risk", "Customer delivery deadline breached. Downstream delivery sequence at risk of cascading delay.",
                "Customer Impact", "High likelihood of recipient inquiry or missed delivery window penalty."
            ),
            "Route Deviation": (
                "Fuel & Mileage Inflation", "Increased vehicle mileage expands fuel consumption and road wear.",
                "Schedule Impact", "Additional transit time may delay subsequent planned stops."
            ),
            "Abnormal Speed": (
                "Fleet Safety Hazard", "Elevated collision probability and severe tire/brake wear.",
                "Regulatory Compliance", "Breach of corporate safety policy and commercial speed limits."
            ),
            "Fuel Consumption": (
                "Operating Cost Expansion", "Disproportionate fuel burn rate increases trip operating expenditure.",
                "Emissions & Efficiency", "Indicates sub-optimal driving behavior or combustion inefficiency."
            ),
            "Vehicle Maintenance": (
                "Catastrophic Breakdown Risk", "Abnormal oil pressure or coolant overheat risks permanent engine seizure.",
                "Vehicle Availability", "Immediate inspection required to prevent unplanned roadside breakdown."
            ),
            "Unexpected Stoppage": (
                "Vehicle Inactivity", "Mid-trip standstill delays delivery timeline while engine continues idle fuel burn.",
                "Security & Safety", "Unscheduled prolonged halt warrants driver welfare verification."
            )
        }
        imp = impact_map.get(cat, ("Operational Risk", "Anomaly deviates from expected fleet envelope.", "Audit Tracking", "Logged for supervisory review."))
        st.markdown(f"""
        <div class="logi-glass-card">
            <div style="font-size: 0.92rem; font-weight: 700; color: #F8FAFC; margin-bottom: 10px;">💥 Operational Impact Assessment</div>
            <div class="hypothesis-card" style="border-left-color: #F59E0B;">
                <b style="color: #FCD34D;">{imp[0]}:</b> {imp[1]}
            </div>
            <div class="hypothesis-card" style="border-left-color: #3B82F6; margin-bottom: 0;">
                <b style="color: #93C5FD;">{imp[2]}:</b> {imp[3]}
            </div>
        </div>
        """, unsafe_allow_html=True)

    # ==========================================
    # RIGHT PANEL: ROOT CAUSE & DECISION SUPPORT
    # ==========================================
    with col_side:
        str_val = rca["evidence_strength"]
        if str_val == "High":
            strength_html = """
            <div style="background: rgba(16, 185, 129, 0.12); border: 1px solid rgba(16, 185, 129, 0.4); border-radius: 10px; padding: 12px 14px; margin-bottom: 12px;">
                <div style="font-size: 0.84rem; font-weight: 800; color: #6EE7B7; margin-bottom: 4px;">🎯 Evidence Strength: HIGH</div>
                <div style="font-size: 0.78rem; color: #CBD5E1;">Direct physical sensor threshold breach corroborated by multiple telemetry points.</div>
            </div>
            """
        else:
            strength_html = """
            <div style="background: rgba(59, 130, 246, 0.12); border: 1px solid rgba(59, 130, 246, 0.4); border-radius: 10px; padding: 12px 14px; margin-bottom: 12px;">
                <div style="font-size: 0.84rem; font-weight: 800; color: #93C5FD; margin-bottom: 4px;">📊 Evidence Strength: MEDIUM</div>
                <div style="font-size: 0.78rem; color: #CBD5E1;">Statistically significant anomaly; qualified operational hypothesis.</div>
            </div>
            """

        causes_html = "".join([
            f'<div class="hypothesis-card"><b style="color:#6EE7B7;">#{i}</b> &nbsp;{c}</div>'
            for i, c in enumerate(rca["possible_causes"], 1)
        ])

        actions_html = "".join([
            f'<div class="hypothesis-card" style="border-left-color:#34D399;"><b style="color:#34D399;">Option {j}:</b> {act}</div>'
            for j, act in enumerate(rca["recommended_actions"], 1)
        ])

        st.markdown(f"""
        <div class="logi-glass-card">
            <div style="font-size: 0.94rem; font-weight: 700; color: #F8FAFC; margin-bottom: 12px;">🧠 Root-Cause Analysis</div>
            {strength_html}
            <div style="font-size: 0.78rem; color: #94A3B8; margin-bottom: 14px; line-height: 1.5;">
                <b style="color: #CBD5E1;">Scientific Rationale:</b> {rca['scientific_rationale']}
            </div>
            <div style="font-size: 0.82rem; font-weight: 700; color: #F8FAFC; margin-bottom: 8px;">🔬 Possible Causes (Hypotheses vs Facts)</div>
            {causes_html}
            <div style="font-size: 0.82rem; font-weight: 700; color: #F8FAFC; margin: 14px 0 8px 0;">❓ Missing Information / Unknowns</div>
            <div style="background: rgba(8, 13, 11, 0.65); border: 1px solid rgba(255,255,255,0.06); border-radius: 8px; padding: 10px 12px; font-size: 0.77rem; color: #94A3B8; line-height: 1.55;">
                &bull; Real-time road construction &amp; weather feed not attached.<br>
                &bull; Consignee loading dock delay duration not logged.<br>
                &bull; Driver subjective log unavailable.
            </div>
        </div>
        <div class="logi-glass-card">
            <div style="font-size: 0.94rem; font-weight: 700; color: #F8FAFC; margin-bottom: 10px;">🛠️ Recommended Corrective Actions</div>
            {actions_html}
        </div>
        """, unsafe_allow_html=True)

        # Interactive Transition Button
        def _nav_to_resolution(anom_id):
            st.session_state["active_resolution_id"] = anom_id
            st.session_state["res_selected_anomaly_id"] = anom_id
            st.session_state["nav_target"] = "⚙️ 5. Resolution Centre"

        st.button(
            "🚀 Proceed to Resolution Centre for this Incident",
            type="primary",
            on_click=_nav_to_resolution,
            args=(selected_id,),
            use_container_width=True
        )
