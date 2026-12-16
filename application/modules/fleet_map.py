import streamlit as st
import folium
from streamlit_folium import st_folium
import pandas as pd
import sqlite3
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from config import config
from resolution_engine.database import get_connection

@st.cache_data
def get_trip_coordinates(veh_id, trip_id, max_points=1000):
    """
    Extracts chronological GPS track coordinates for a specific vehicle and trip from gps_clean.tsv.
    """
    tsv_path = config.PROCESSED_GPS_TSV
    if not os.path.exists(tsv_path):
        return []
    coords = []
    with open(tsv_path, 'r', encoding='utf-8') as f:
        for line in f:
            parts = line.strip().split('\t')
            if len(parts) >= 6:
                try:
                    v = int(parts[0])
                    t = int(parts[1])
                    if v == veh_id and t == trip_id:
                        lat = float(parts[3])
                        lon = float(parts[4])
                        speed = float(parts[5])
                        coords.append((lat, lon, speed))
                        if len(coords) >= max_points:
                            break
                except (ValueError, IndexError):
                    continue
    return coords

def render_fleet_map(on_select_anomaly=None):
    st.markdown("""
    <div class="logi-section-head">
        <div>
            <div class="logi-section-title">
                <span style="color: #10B981;">🗺️</span> Interactive Fleet Operations Map
            </div>
            <div class="logi-section-sub">
                Real-world geographic telemetry monitoring powered by OpenStreetMap and Apache Hadoop outputs
            </div>
        </div>
        <div style="display: flex; gap: 10px; align-items: center;">
            <span class="pulse-dot"></span>
            <span style="font-size: 0.74rem; color: #6EE7B7; font-family: var(--font-mono); font-weight: 600; letter-spacing: 0.05em;">GEO TELEMETRY LIVE</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Data Integrity & Telemetry Notice
    st.markdown("""
    <div style="background: rgba(14, 23, 19, 0.72); border: 1px solid rgba(16, 185, 129, 0.22); border-left: 3px solid #10B981; border-radius: 10px; padding: 10px 14px; margin-bottom: 16px; font-size: 0.80rem; color: #CBD5E1; line-height: 1.45;">
        <b style="color: #6EE7B7;">📍 Historical Telemetry Disclosure:</b> Geographic coordinates represent last recorded positions from vehicle telemetry.
        Markers correspond to anomalies identified by Hadoop MapReduce processing. Vehicles and trips without GPS telemetry are disclosed in the monitoring registry.
    </div>
    """, unsafe_allow_html=True)

    # Fetch all anomalies with coordinates
    conn = get_connection()
    df_geo = pd.read_sql_query('''
        SELECT anomaly_id, category, entity_id, veh_id, trip_id, latitude, longitude, 
               severity, observed_val, expected_val, reason, evidence, status
        FROM anomalies 
        WHERE latitude IS NOT NULL AND longitude IS NOT NULL
    ''', conn)
    conn.close()

    if df_geo.empty:
        st.warning("No geographic coordinates found in anomaly database.")
        return

    # Filter Controls
    c_f1, c_f2, c_f3, c_f4 = st.columns([1, 1, 1, 1.5])

    with c_f1:
        cat_options = ["All Categories"] + sorted(list(df_geo["category"].unique()))
        selected_cat = st.selectbox("Category Filter", cat_options, key="map_cat")

    with c_f2:
        sev_options = ["All Severities", "Critical", "High", "Medium"]
        selected_sev = st.selectbox("Severity Filter", sev_options, key="map_sev")

    with c_f3:
        status_options = ["All Statuses", "Unresolved", "Resolved", "Mitigated"]
        selected_status = st.selectbox("Status Filter", status_options, key="map_status")

    with c_f4:
        veh_options = ["All Vehicles"] + sorted([f"Vehicle {int(v)}" for v in df_geo["veh_id"].dropna().unique()])
        selected_veh_str = st.selectbox("Highlight Vehicle Track", veh_options, key="map_veh")

    # Apply Filters
    filtered_geo = df_geo.copy()
    if selected_cat != "All Categories":
        filtered_geo = filtered_geo[filtered_geo["category"] == selected_cat]
    if selected_sev != "All Severities":
        filtered_geo = filtered_geo[filtered_geo["severity"] == selected_sev]
    if selected_status != "All Statuses":
        filtered_geo = filtered_geo[filtered_geo["status"] == selected_status]
    if selected_veh_str != "All Vehicles":
        target_v = int(selected_veh_str.replace("Vehicle ", ""))
        filtered_geo = filtered_geo[filtered_geo["veh_id"] == target_v]

    # Map Filter Summary Strip
    crit_geo = int((filtered_geo["severity"] == "Critical").sum())
    high_geo = int((filtered_geo["severity"] == "High").sum())
    res_geo = int((filtered_geo["status"].isin(["Resolved", "Mitigated"])).sum())
    st.markdown(f"""
    <div style="display: flex; gap: 10px; flex-wrap: wrap; margin: 4px 0 14px 0;">
        <span class="incident-meta-chip" style="border-color: rgba(16, 185, 129, 0.35); color: #6EE7B7;">📍 {len(filtered_geo)} Active Geo-Markers</span>
        <span class="badge-critical">CRITICAL: {crit_geo}</span>
        <span class="badge-high">HIGH: {high_geo}</span>
        <span class="badge-resolved">RESOLVED/MITIGATED: {res_geo}</span>
    </div>
    """, unsafe_allow_html=True)

    # Map Center: Mean of filtered points or default config
    if not filtered_geo.empty:
        center_lat = filtered_geo["latitude"].mean()
        center_lon = filtered_geo["longitude"].mean()
    else:
        center_lat = config.MAP_DEFAULTS["center_lat"]
        center_lon = config.MAP_DEFAULTS["center_lon"]

    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=config.MAP_DEFAULTS["default_zoom"],
        tiles="OpenStreetMap"
    )

    # Dark Glassmorphic Legend HTML
    legend_html = """
    <div style="position: fixed;
                bottom: 24px; left: 24px; width: 245px;
                background: rgba(10, 16, 13, 0.92); color: #F8FAFC;
                border: 1px solid rgba(16, 185, 129, 0.45); z-index: 9999; font-size: 11.5px;
                font-family: 'Plus Jakarta Sans', sans-serif; line-height: 1.7;
                padding: 12px 14px; border-radius: 10px; box-shadow: 0 8px 24px rgba(0,0,0,0.65);">
        <div style="font-weight: 700; color: #6EE7B7; letter-spacing: 0.05em; text-transform: uppercase; font-size: 10.5px; margin-bottom: 6px; border-bottom: 1px solid rgba(16, 185, 129, 0.2); padding-bottom: 4px;">
            Fleet Incident Legend
        </div>
        <div><i style="background: #EF4444; border-radius: 50%; width: 9px; height: 9px; display: inline-block; margin-right: 6px;"></i> Unexpected Stoppage (&ge; 3m)</div>
        <div><i style="background: #B91C1C; border-radius: 50%; width: 9px; height: 9px; display: inline-block; margin-right: 6px;"></i> Critical Speed (&ge; 125 km/h)</div>
        <div><i style="background: #F59E0B; border-radius: 50%; width: 9px; height: 9px; display: inline-block; margin-right: 6px;"></i> Speed Limit Exceeded (&gt; 100 km/h)</div>
        <div><i style="background: #A855F7; border-radius: 50%; width: 9px; height: 9px; display: inline-block; margin-right: 6px;"></i> Fuel Consumption Spike</div>
        <div><i style="background: #10B981; border-radius: 50%; width: 9px; height: 9px; display: inline-block; margin-right: 6px;"></i> Resolved Operational Incident</div>
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend_html))

    # If a specific vehicle is selected, draw its historical GPS route trail
    if selected_veh_str != "All Vehicles":
        target_v = int(selected_veh_str.replace("Vehicle ", ""))
        target_trips = df_geo[df_geo["veh_id"] == target_v]["trip_id"].unique()
        if len(target_trips) > 0:
            active_trip = int(target_trips[0])
            trail_coords = get_trip_coordinates(target_v, active_trip)
            if trail_coords:
                lat_lon_line = [(c[0], c[1]) for c in trail_coords]
                folium.PolyLine(
                    locations=lat_lon_line,
                    color="#10B981",
                    weight=4,
                    opacity=0.85,
                    tooltip=f"Vehicle {target_v} (Trip {active_trip}) Historical Trail ({len(trail_coords)} points)"
                ).add_to(m)

                folium.CircleMarker(
                    location=lat_lon_line[0],
                    radius=6,
                    color="#10B981",
                    fill=True,
                    fill_color="#10B981",
                    popup="Trip Start Position"
                ).add_to(m)

                folium.CircleMarker(
                    location=lat_lon_line[-1],
                    radius=6,
                    color="#3B82F6",
                    fill=True,
                    fill_color="#3B82F6",
                    popup="Last Known Vehicle Position"
                ).add_to(m)

    # Plot Anomaly Incident Markers
    for _, row in filtered_geo.iterrows():
        lat, lon = row["latitude"], row["longitude"]
        cat = row["category"]
        sev = row["severity"]
        anom_id = row["anomaly_id"]
        status = row["status"]

        if status == "Resolved":
            marker_color = "green"
            icon_name = "check"
        elif cat == "Unexpected Stoppage":
            marker_color = "red"
            icon_name = "pause"
        elif cat == "Abnormal Speed":
            marker_color = "darkred" if sev == "Critical" else "orange"
            icon_name = "dashboard"
        else:
            marker_color = "purple"
            icon_name = "warning-sign"

        sev_bg = '#DC2626' if sev == 'Critical' else ('#D97706' if sev == 'High' else '#CA8A04')
        stat_bg = '#059669' if status == 'Resolved' else '#475569'
        popup_html = f"""
        <div style="font-family: 'Plus Jakarta Sans', Arial, sans-serif; min-width: 260px; padding: 8px; background: #0E1613; color: #F8FAFC; border-radius: 8px; border: 1px solid rgba(16,185,129,0.35);">
            <h4 style="margin: 0 0 6px 0; color: #6EE7B7; font-size: 13.5px;">🚨 {cat}</h4>
            <span style="background-color: {sev_bg}; color: white; padding: 2px 7px; border-radius: 4px; font-size: 10.5px; font-weight: bold;">
                {sev.upper()} SEVERITY
            </span>
            &nbsp;
            <span style="background-color: {stat_bg}; color: white; padding: 2px 7px; border-radius: 4px; font-size: 10.5px;">
                {status.upper()}
            </span>
            <hr style="margin: 8px 0; border-color: rgba(16,185,129,0.2);">
            <div style="font-size: 11.5px; line-height: 1.5; color: #CBD5E1;">
                <b>ID:</b> <code style="color:#6EE7B7;">{anom_id}</code><br>
                <b>Entity:</b> {row['entity_id']}<br>
                <b>GPS Coords:</b> {lat:.4f}, {lon:.4f}<br>
                <b>Observed:</b> {row['observed_val']}<br>
                <b>Benchmark:</b> {row['expected_val']}<br>
            </div>
            <p style="margin: 6px 0 0 0; font-size: 11.5px; color: #94A3B8; border-left: 2px solid #10B981; padding-left: 6px;">{row['reason']}</p>
        </div>
        """

        folium.Marker(
            location=[lat, lon],
            popup=folium.Popup(popup_html, max_width=320),
            tooltip=f"{cat} - {anom_id} ({sev})",
            icon=folium.Icon(color=marker_color, icon=icon_name, prefix="glyphicon")
        ).add_to(m)

    # Render Map & Geo Triage Side-by-Side
    col_map, col_details = st.columns([2.6, 1.25])

    with col_map:
        st_data = st_folium(m, width="100%", height=580, returned_objects=[])

    with col_details:
        st.markdown(f"""
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
            <div style="font-size: 0.92rem; font-weight: 700; color: #F8FAFC;">📋 Geo-Located Incidents</div>
            <span class="kpi-badge">{len(filtered_geo)} PINNED</span>
        </div>
        """, unsafe_allow_html=True)

        def _nav_to_inv_from_map(anom_id):
            st.session_state["selected_anomaly_id"] = anom_id
            st.session_state["inv_selected_anomaly_id"] = anom_id
            st.session_state["nav_target"] = "🔍 4. Investigation Centre"

        for _, inc in filtered_geo.head(6).iterrows():
            sev = inc["severity"]
            badge_cls = "badge-critical" if sev == "Critical" else ("badge-high" if sev == "High" else "badge-medium")
            reason_cls = "critical" if sev == "Critical" else ("high" if sev == "High" else "")
            with st.container(border=True):
                st.markdown(f"""
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px;">
                    <span class="{badge_cls}">[{sev.upper()}] {inc['category']}</span>
                    <span style="font-family: var(--font-mono); font-size: 0.70rem; color: #94A3B8;">{inc['anomaly_id']}</span>
                </div>
                <div style="display: flex; gap: 6px; flex-wrap: wrap; margin: 4px 0;">
                    <span class="incident-meta-chip">🚚 {inc['entity_id']}</span>
                    <span class="incident-meta-chip">📍 {inc['latitude']:.4f}, {inc['longitude']:.4f}</span>
                </div>
                <div class="incident-reason-box {reason_cls}">
                    {inc['observed_val']}
                </div>
                """, unsafe_allow_html=True)
                st.button(
                    "🔍 Investigate Incident",
                    key=f"btn_map_{inc['anomaly_id']}",
                    on_click=_nav_to_inv_from_map,
                    args=(inc["anomaly_id"],),
                    use_container_width=True
                )
