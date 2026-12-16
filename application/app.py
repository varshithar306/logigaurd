import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import folium
from streamlit_folium import st_folium
import sqlite3
import os
import sys

# Add project root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from config import config
from resolution_engine.database import get_connection
from resolution_engine.engine import (
    apply_resolution, 
    rollback_resolution, 
    get_resolution_history, 
    get_rollbacks_history, 
    get_simulated_updates
)
from root_cause_analysis.analyzer import analyze_anomaly
from hadoop.hadoop_runner import run_ssh_command
from application.modules.fleet_map import render_fleet_map
from application.modules.investigation_centre import render_investigation_centre

# Page Configuration
st.set_page_config(
    page_title="LogiGuard | Enterprise Fleet Operations & Decision Support",
    page_icon="🚚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Load Premium LOGISync Enterprise Stylesheet
css_path = os.path.join(os.path.dirname(__file__), "styles.css")
if os.path.exists(css_path):
    with open(css_path, "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# Helper function to query database
def query_db(query, params=()):
    conn = get_connection()
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df

# Navigation Options
NAV_MODULES = [
    "📊 1. Command Centre",
    "🗺️ 2. Fleet Map",
    "🚨 3. Anomaly Monitoring",
    "🔍 4. Investigation Centre",
    "⚙️ 5. Resolution Centre",
    "📈 6. Analytics & Reports",
    "🐘 7. System Monitoring"
]

# Handle Cross-Module Programmatic Navigation
if "nav_target" in st.session_state and st.session_state["nav_target"] in NAV_MODULES:
    st.session_state["main_nav_radio"] = st.session_state.pop("nav_target")

if "main_nav_radio" not in st.session_state or st.session_state["main_nav_radio"] not in NAV_MODULES:
    st.session_state["main_nav_radio"] = NAV_MODULES[0]

# Sidebar Brand Header
st.sidebar.markdown("""
<div style="padding: 10px 0 16px 0; border-bottom: 1px solid rgba(16, 185, 129, 0.12); margin-bottom: 14px;">
    <div style="display: flex; align-items: center; gap: 10px;">
        <div style="background: rgba(16, 185, 129, 0.15); border: 1px solid rgba(16, 185, 129, 0.3); border-radius: 8px; width: 36px; height: 36px; display: flex; align-items: center; justify-content: center; font-size: 1.2rem;">🚚</div>
        <div>
            <div style="font-size: 1.1rem; font-weight: 800; letter-spacing: -0.02em; color: #FFFFFF;">LOGIGUARD</div>
            <div style="font-size: 0.68rem; color: #6EE7B7; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase;">Enterprise Fleet Ops</div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

menu = st.sidebar.radio(
    "Operations Navigation",
    NAV_MODULES,
    key="main_nav_radio"
)

st.sidebar.markdown("""
<div style="background: rgba(14, 23, 19, 0.65); border: 1px solid rgba(16, 185, 129, 0.12); border-radius: 8px; padding: 12px; margin-top: 18px;">
    <div style="font-size: 0.72rem; font-weight: 700; color: #6EE7B7; text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 8px; display: flex; align-items: center; gap: 6px;">
        <span class="pulse-dot"></span> Cluster Telemetry
    </div>
    <div style="font-size: 0.76rem; color: #94A3B8; margin-bottom: 4px;">• <b>Engine:</b> Hadoop 3.4.3 Streaming</div>
    <div style="font-size: 0.76rem; color: #94A3B8; margin-bottom: 4px;">• <b>ResourceMgr:</b> YARN Active</div>
    <div style="font-size: 0.76rem; color: #94A3B8; margin-bottom: 4px;">• <b>HDFS Free:</b> 3.37 GB / 11.21 GB</div>
    <div style="font-size: 0.76rem; color: #94A3B8;">• <b>MapReduce Jobs:</b> 3/3 Succeeded</div>
</div>
<div style="margin-top: 14px; text-align: center; font-size: 0.68rem; color: #475569;">
    BDT Academic Autonomous Project &copy; 2026
</div>
""", unsafe_allow_html=True)

# Top Brand Header Banner
st.markdown("""
<div class="logi-header-banner">
    <div>
        <div class="logi-brand-badge"><span class="pulse-dot"></span> FLEET INTELLIGENCE PLATFORM</div>
        <h1 class="logi-brand-title">LogiGuard Operations Control</h1>
        <div class="logi-brand-sub">Hadoop MapReduce Telematics Ingestion &bull; Real-Time Causal Investigation &bull; Decision Support</div>
    </div>
    <div class="logi-header-chips">
        <div class="logi-chip logi-chip-active">🟢 YARN ACTIVE</div>
        <div class="logi-chip">🐘 HADOOP 3.4.3</div>
        <div class="logi-chip">🛡️ 100% AUDIT BACKED</div>
    </div>
</div>
""", unsafe_allow_html=True)

# ==============================================================================
# MODULE 1: COMMAND CENTRE
# ==============================================================================
if menu == "📊 1. Command Centre":
    # Live KPI Queries from SQLite Database
    total_processed = 249231 + 15628 + 150000
    total_anomalies = query_db("SELECT count(*) as count FROM anomalies")['count'][0]
    resolved_count = query_db("SELECT count(*) as count FROM anomalies WHERE status IN ('Resolved', 'Mitigated')")['count'][0]
    unresolved_count = total_anomalies - resolved_count
    critical_count = query_db("SELECT count(*) as count FROM anomalies WHERE severity = 'Critical'")['count'][0]
    high_count = query_db("SELECT count(*) as count FROM anomalies WHERE severity = 'High'")['count'][0]
    geo_count = query_db("SELECT count(*) as count FROM anomalies WHERE latitude IS NOT NULL")['count'][0]

    # Section Header
    st.markdown("""
    <div class="logi-section-head">
        <div>
            <div class="logi-section-title">
                <span style="color: #10B981;">📊</span> Command Centre Operations Matrix
            </div>
            <div class="logi-section-sub">
                Hadoop MapReduce telematics pipeline &bull; Real-time fleet anomaly detection &bull; Incident triage &amp; dispatch
            </div>
        </div>
        <div style="display: flex; gap: 10px; align-items: center;">
            <span class="pulse-dot"></span>
            <span style="font-size: 0.74rem; color: #6EE7B7; font-family: var(--font-mono); font-weight: 600; letter-spacing: 0.05em;">LIVE STREAM ACTIVE</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 4-Card KPI Metric Ribbon
    st.markdown(f"""
    <div class="kpi-grid">
        <div class="kpi-panel">
            <div class="kpi-top-row">
                <span class="kpi-label">Ingested Records</span>
                <span class="kpi-badge">HADOOP INGEST</span>
            </div>
            <div class="kpi-val">{total_processed:,}</div>
            <div class="kpi-foot">
                <span class="kpi-foot-highlight">&bull; 3 Datasets</span>
                <span>Telematics, Delivery, Stops</span>
            </div>
        </div>
        <div class="kpi-panel">
            <div class="kpi-top-row">
                <span class="kpi-label">Flagged Anomalies</span>
                <span class="kpi-badge">ACTIVE AUDIT</span>
            </div>
            <div class="kpi-val" style="color: #6EE7B7;">{total_anomalies:,}</div>
            <div class="kpi-foot">
                <span class="kpi-foot-highlight">&bull; 6 Categories</span>
                <span>Hadoop MapReduce Detected</span>
            </div>
        </div>
        <div class="kpi-panel">
            <div class="kpi-top-row">
                <span class="kpi-label">Pending Decisions</span>
                <span class="kpi-badge" style="border-color: rgba(245, 158, 11, 0.4); color: #FCD34D; background: rgba(245, 158, 11, 0.1);">ACTION REQ</span>
            </div>
            <div class="kpi-val" style="color: #FCD34D;">{unresolved_count:,}</div>
            <div class="kpi-foot">
                <span style="color: #10B981; font-weight: 600;">{resolved_count:,} Resolved</span>
                <span>in Audit Store</span>
            </div>
        </div>
        <div class="kpi-panel">
            <div class="kpi-top-row">
                <span class="kpi-label">Critical Hazards</span>
                <span class="kpi-badge" style="border-color: rgba(239, 68, 68, 0.4); color: #FCA5A5; background: rgba(239, 68, 68, 0.1);">P1 HAZARDS</span>
            </div>
            <div class="kpi-val" style="color: #F87171;">{critical_count:,}</div>
            <div class="kpi-foot">
                <span style="color: #FCA5A5; font-weight: 600;">{high_count:,} High Priority</span>
                <span>in Active Queue</span>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Workspace Split: Left ~62% Operations & Maps/Charts, Right ~38% Priority Triage & Cluster Health
    col_main, col_intel = st.columns([1.65, 1.1])

    with col_main:
        # Fleet Operational Surface (Geospatial Incident Preview)
        st.markdown(f"""
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
            <div style="font-size: 0.92rem; font-weight: 700; color: #F8FAFC; display: flex; align-items: center; gap: 8px;">
                <span>🗺️</span> Fleet Telemetry &amp; Geospatial Incident Surface
            </div>
            <div style="font-size: 0.72rem; color: #94A3B8; font-family: var(--font-mono);">
                {geo_count:,} Geo-Tagged Incidents &bull; Active Cluster Centroid
            </div>
        </div>
        """, unsafe_allow_html=True)

        # Build Embedded Folium Map
        geo_df = query_db("""
            SELECT anomaly_id, category, severity, latitude, longitude, entity_id, reason, observed_val
            FROM anomalies 
            WHERE latitude IS NOT NULL 
            ORDER BY CASE severity WHEN 'Critical' THEN 1 WHEN 'High' THEN 2 WHEN 'Medium' THEN 3 ELSE 4 END
            LIMIT 45
        """)

        # Centroid
        center_lat = geo_df['latitude'].mean() if not geo_df.empty else 42.282
        center_lon = geo_df['longitude'].mean() if not geo_df.empty else -83.722

        m_cmd = folium.Map(
            location=[center_lat, center_lon],
            zoom_start=12,
            tiles="OpenStreetMap",
            control_scale=True
        )

        sev_colors = {
            "Critical": "#EF4444",
            "High": "#F59E0B",
            "Medium": "#EAB308",
            "Low": "#3B82F6"
        }

        for _, row in geo_df.iterrows():
            c = sev_colors.get(row['severity'], "#10B981")
            popup_html = f"""
            <div style="font-family: sans-serif; font-size: 11px; min-width: 160px;">
                <b style="color:{c};">[{row['severity']}] {row['category']}</b><br>
                <b>ID:</b> {row['anomaly_id']}<br>
                <b>Entity:</b> {row['entity_id']}<br>
                <b>Issue:</b> {row['reason'][:60]}...
            </div>
            """
            folium.CircleMarker(
                location=[row['latitude'], row['longitude']],
                radius=6 if row['severity'] in ['Critical', 'High'] else 4.5,
                color=c,
                fill=True,
                fill_color=c,
                fill_opacity=0.85,
                weight=1.5,
                popup=folium.Popup(popup_html, max_width=220)
            ).add_to(m_cmd)

        st_folium(m_cmd, height=330, width="100%", returned_objects=[])

        st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

        # Charts Row
        col_c1, col_c2 = st.columns(2)
        
        with col_c1:
            st.markdown("""
            <div style="font-size: 0.86rem; font-weight: 700; color: #F8FAFC; margin-bottom: 6px; display: flex; align-items: center; gap: 6px;">
                <span>📌</span> Incidents by Category
            </div>
            """, unsafe_allow_html=True)
            df_cat = query_db("SELECT category, count(*) as count FROM anomalies GROUP BY category ORDER BY count DESC")
            fig_cat = px.pie(
                df_cat, values='count', names='category', hole=0.55,
                color_discrete_sequence=['#10B981', '#059669', '#34D399', '#047857', '#6EE7B7', '#A7F3D0']
            )
            fig_cat.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Plus Jakarta Sans", color="#94A3B8", size=11),
                margin=dict(t=10, b=10, l=10, r=10),
                height=250,
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=-0.35,
                    xanchor="center",
                    x=0.5,
                    font=dict(size=10, color="#94A3B8")
                )
            )
            fig_cat.update_traces(
                textposition='inside',
                textinfo='percent',
                marker=dict(line=dict(color='#080D0B', width=2))
            )
            st.plotly_chart(fig_cat, use_container_width=True)

        with col_c2:
            st.markdown("""
            <div style="font-size: 0.86rem; font-weight: 700; color: #F8FAFC; margin-bottom: 6px; display: flex; align-items: center; gap: 6px;">
                <span>⚡</span> Severity Distribution
            </div>
            """, unsafe_allow_html=True)
            df_sev = query_db("SELECT severity, count(*) as count FROM anomalies GROUP BY severity ORDER BY count DESC")
            sev_palette = {"Critical": "#EF4444", "High": "#F59E0B", "Medium": "#EAB308", "Low": "#3B82F6"}
            fig_sev = px.bar(
                df_sev, x='severity', y='count', color='severity',
                color_discrete_map=sev_palette, text='count'
            )
            fig_sev.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Plus Jakarta Sans", color="#94A3B8", size=11),
                margin=dict(t=10, b=10, l=10, r=10),
                height=250,
                showlegend=False,
                xaxis=dict(
                    title=None,
                    gridcolor="rgba(16, 185, 129, 0.06)",
                    tickfont=dict(color="#CBD5E1", size=11)
                ),
                yaxis=dict(
                    title=None,
                    gridcolor="rgba(16, 185, 129, 0.08)",
                    tickfont=dict(color="#64748B", size=10)
                )
            )
            fig_sev.update_traces(
                marker=dict(line=dict(color='rgba(255,255,255,0.1)', width=1)),
                textposition='outside',
                textfont=dict(color="#F8FAFC", size=10, family="JetBrains Mono")
            )
            st.plotly_chart(fig_sev, use_container_width=True)

    with col_intel:
        # Priority Incident Triage Panel
        st.markdown("""
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
            <div style="font-size: 0.92rem; font-weight: 700; color: #F8FAFC; display: flex; align-items: center; gap: 8px;">
                <span>🚨</span> Urgent Operational Triage
            </div>
            <span class="badge-critical">IMMEDIATE ACTION</span>
        </div>
        """, unsafe_allow_html=True)

        urgent_df = query_db("""
            SELECT anomaly_id, category, entity_id, severity, observed_val, reason, status, context
            FROM anomalies 
            WHERE status = 'Unresolved' AND severity IN ('Critical', 'High')
            ORDER BY rowid DESC 
            LIMIT 5
        """)

        def _open_investigation_from_cmd(anom_id):
            st.session_state["selected_anomaly_id"] = anom_id
            st.session_state["inv_selected_anomaly_id"] = anom_id
            st.session_state["nav_target"] = "🔍 4. Investigation Centre"

        if urgent_df.empty:
            st.success("🎉 No outstanding critical incidents in the queue. All high-priority items resolved!")
        else:
            for idx, item in urgent_df.iterrows():
                is_crit = item['severity'] == 'Critical'
                badge_cls = "badge-critical" if is_crit else "badge-high"
                reason_cls = "critical" if is_crit else "high"
                with st.container(border=True):
                    # Header row
                    st.markdown(f"""
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px;">
                        <span class="{badge_cls}">[{item['severity'].upper()}] {item['category']}</span>
                        <span style="font-family: var(--font-mono); font-size: 0.74rem; color: #94A3B8;">{item['anomaly_id']}</span>
                    </div>
                    <div style="display: flex; gap: 6px; flex-wrap: wrap; margin-top: 4px; margin-bottom: 6px;">
                        <span class="incident-meta-chip">🚚 {item['entity_id']}</span>
                        <span class="incident-meta-chip">📍 {item['context']}</span>
                    </div>
                    <div class="incident-reason-box {reason_cls}">
                        <b>Issue:</b> {item['reason']}
                    </div>
                    <div style="font-family: var(--font-mono); font-size: 0.70rem; color: #64748B; margin-bottom: 8px;">
                        Telemetry: {item['observed_val']}
                    </div>
                    """, unsafe_allow_html=True)

                    st.button(
                        "🔍 Investigate Incident",
                        key=f"cmd_inv_{item['anomaly_id']}",
                        on_click=_open_investigation_from_cmd,
                        args=(item["anomaly_id"],),
                        use_container_width=True
                    )

        # Cluster Telemetry & Engine Health Card
        st.markdown("""
        <div style="margin-top: 14px; background: linear-gradient(145deg, rgba(14, 23, 19, 0.75) 0%, rgba(10, 16, 13, 0.85) 100%); border: 1px solid rgba(16, 185, 129, 0.16); border-radius: 12px; padding: 14px 16px;">
            <div style="font-size: 0.82rem; font-weight: 700; color: #6EE7B7; text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 10px; display: flex; align-items: center; gap: 6px;">
                <span class="pulse-dot"></span> Cluster Telemetry &amp; Engine Health
            </div>
            <div class="telemetry-row">
                <span class="telemetry-key">🐘 Hadoop Streaming Engine</span>
                <span class="telemetry-val" style="color: #6EE7B7;">v3.4.3 Ready</span>
            </div>
            <div class="telemetry-row">
                <span class="telemetry-key">⚡ YARN Resource Manager</span>
                <span class="telemetry-val" style="color: #34D399;">Active &bull; 0 Failed</span>
            </div>
            <div class="telemetry-row">
                <span class="telemetry-key">💾 HDFS Allocated Capacity</span>
                <span class="telemetry-val">3.37 GB / 11.21 GB</span>
            </div>
            <div class="telemetry-row">
                <span class="telemetry-key">🛡️ SQLite Forensic Audit Store</span>
                <span class="telemetry-val" style="color: #6EE7B7;">100% Integrity</span>
            </div>
            <div class="telemetry-row">
                <span class="telemetry-key">🔄 MapReduce Detection Pipelines</span>
                <span class="telemetry-val" style="color: #34D399;">3/3 Succeeded</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

# ==============================================================================
# MODULE 2: FLEET MAP
# ==============================================================================
elif menu == "🗺️ 2. Fleet Map":
    render_fleet_map()

# ==============================================================================
# MODULE 3: ANOMALY MONITORING
# ==============================================================================
elif menu == "🚨 3. Anomaly Monitoring":
    st.markdown("""
    <div class="logi-section-head">
        <div>
            <div class="logi-section-title">
                <span style="color: #10B981;">🚨</span> Operational Anomaly Registry
            </div>
            <div class="logi-section-sub">
                Structured 6-category anomaly registry synchronized directly with Apache Hadoop MapReduce outputs
            </div>
        </div>
        <div style="display: flex; gap: 10px; align-items: center;">
            <span class="pulse-dot"></span>
            <span style="font-size: 0.74rem; color: #6EE7B7; font-family: var(--font-mono); font-weight: 600; letter-spacing: 0.05em;">6-CATEGORY TELEMETRY</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Category Breakdown Mini-Cards
    cat_counts_df = query_db("SELECT category, count(*) as count FROM anomalies GROUP BY category")
    cat_counts = dict(zip(cat_counts_df["category"], cat_counts_df["count"]))
    st.markdown(f"""
    <div style="display: grid; grid-template-columns: repeat(6, 1fr); gap: 10px; margin-bottom: 18px;">
        <div class="meta-item">
            <div class="meta-label">A. Delivery Delay</div>
            <div class="meta-val-mono">{cat_counts.get('Delivery Delay', 0):,}</div>
        </div>
        <div class="meta-item">
            <div class="meta-label">B. Route Deviation</div>
            <div class="meta-val-mono">{cat_counts.get('Route Deviation', 0):,}</div>
        </div>
        <div class="meta-item">
            <div class="meta-label">C. Abnormal Speed</div>
            <div class="meta-val-mono">{cat_counts.get('Abnormal Speed', 0):,}</div>
        </div>
        <div class="meta-item">
            <div class="meta-label">D. Fuel Spike</div>
            <div class="meta-val-mono">{cat_counts.get('Fuel Consumption', 0):,}</div>
        </div>
        <div class="meta-item">
            <div class="meta-label">E. Maintenance</div>
            <div class="meta-val-mono">{cat_counts.get('Vehicle Maintenance', 0):,}</div>
        </div>
        <div class="meta-item">
            <div class="meta-label">F. Stoppages</div>
            <div class="meta-val-mono">{cat_counts.get('Unexpected Stoppage', 0):,}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    tab_all, tab_del, tab_route, tab_spd, tab_fuel, tab_maint, tab_stop = st.tabs([
        "All Anomalies",
        "A. Delivery Delays",
        "B. Route Deviations",
        "C. Abnormal Speeds",
        "D. Fuel Consumption",
        "E. Vehicle Maintenance",
        "F. Unexpected Stoppages"
    ])

    with tab_all:
        st.markdown("""
        <div style="font-size: 0.92rem; font-weight: 700; color: #F8FAFC; margin-bottom: 8px;">📋 Fleet-Wide Operational Filter</div>
        """, unsafe_allow_html=True)
        c1, c2, c3 = st.columns(3)
        with c1:
            sel_cat = st.selectbox("Category", ["All"] + list(query_db("SELECT DISTINCT category FROM anomalies")['category']))
        with c2:
            sel_sev = st.selectbox("Severity", ["All", "Critical", "High", "Medium", "Low"])
        with c3:
            sel_stat = st.selectbox("Status", ["All", "Unresolved", "Resolved", "Mitigated"])

        q = "SELECT anomaly_id, category, entity_id, severity, observed_val, reason, status FROM anomalies WHERE 1=1"
        p = []
        if sel_cat != "All":
            q += " AND category = ?"
            p.append(sel_cat)
        if sel_sev != "All":
            q += " AND severity = ?"
            p.append(sel_sev)
        if sel_stat != "All":
            q += " AND status = ?"
            p.append(sel_stat)

        q += " LIMIT 150"
        df_tab_all = query_db(q, p)
        st.markdown(f"<div class='incident-meta-chip' style='margin-bottom: 8px;'>Showing {len(df_tab_all)} matching records (limit 150)</div>", unsafe_allow_html=True)
        st.dataframe(df_tab_all, use_container_width=True, height=420)

    with tab_del:
        st.markdown("""
        <div class="logi-glass-card" style="padding: 12px 16px; margin-bottom: 12px;">
            <div style="font-size: 0.92rem; font-weight: 700; color: #F8FAFC;">🚚 Category A: Delivery Delay Records</div>
            <div style="font-size: 0.78rem; color: #94A3B8;">Delivery stops where actual arrival exceeded scheduled delivery window cutoff (+15m).</div>
        </div>
        """, unsafe_allow_html=True)
        df_del = query_db("""
            SELECT anomaly_id, route_id, driver_id, stop_id, observed_val as actual_arrival, 
                   expected_val as scheduled_window, severity, reason, status 
            FROM anomalies WHERE category = 'Delivery Delay' LIMIT 100
        """)
        st.dataframe(df_del, use_container_width=True, height=400)

    with tab_route:
        st.markdown("""
        <div class="logi-glass-card" style="padding: 12px 16px; margin-bottom: 12px;">
            <div style="font-size: 0.92rem; font-weight: 700; color: #F8FAFC;">🔄 Category B: Route Deviation Records</div>
            <div style="font-size: 0.78rem; color: #94A3B8;">Routes exhibiting stop sequence reordering or planned vs actual distance expansion (&gt;20%).</div>
        </div>
        """, unsafe_allow_html=True)
        df_route = query_db("""
            SELECT anomaly_id, route_id, driver_id, observed_val, expected_val, severity, reason, status 
            FROM anomalies WHERE category = 'Route Deviation' LIMIT 100
        """)
        st.dataframe(df_route, use_container_width=True, height=400)

    with tab_spd:
        st.markdown("""
        <div class="logi-glass-card" style="padding: 12px 16px; margin-bottom: 12px;">
            <div style="font-size: 0.92rem; font-weight: 700; color: #F8FAFC;">🏎️ Category C: Abnormal Vehicle Speed Telemetry</div>
            <div style="font-size: 0.78rem; color: #94A3B8;">GPS velocity records breaching fleet safety speed limit (100 km/h) or harsh braking.</div>
        </div>
        """, unsafe_allow_html=True)
        df_spd = query_db("""
            SELECT anomaly_id, veh_id, trip_id, latitude, longitude, observed_val as speed, 
                   expected_val as threshold, severity, evidence, status 
            FROM anomalies WHERE category = 'Abnormal Speed'
        """)
        st.dataframe(df_spd, use_container_width=True, height=400)

    with tab_fuel:
        st.markdown("""
        <div class="logi-glass-card" style="padding: 12px 16px; margin-bottom: 12px;">
            <div style="font-size: 0.92rem; font-weight: 700; color: #F8FAFC;">⛽ Category D: Fuel Consumption Telemetry</div>
            <div style="font-size: 0.78rem; color: #94A3B8;">Fuel burn spikes (&gt;18.0 L/hr) derived from Mass Air Flow (MAF) telemetry.</div>
        </div>
        """, unsafe_allow_html=True)
        df_fuel = query_db("""
            SELECT anomaly_id, veh_id, trip_id, observed_val as peak_burn_rate, 
                   expected_val as normal_baseline, severity, evidence, status 
            FROM anomalies WHERE category = 'Fuel Consumption'
        """)
        st.dataframe(df_fuel, use_container_width=True, height=400)

    with tab_maint:
        st.markdown("""
        <div class="logi-glass-card" style="padding: 12px 16px; margin-bottom: 12px;">
            <div style="font-size: 0.92rem; font-weight: 700; color: #F8FAFC;">🔧 Category E: Engine Health &amp; Sensor Anomalies</div>
            <div style="font-size: 0.78rem; color: #94A3B8;">Mechanical telemetry threshold breaches: low oil pressure (&lt;1.8 bar) and coolant overheating (&gt;88°C).</div>
        </div>
        <div style="background: rgba(14, 23, 19, 0.72); border: 1px solid rgba(59, 130, 246, 0.3); border-left: 3px solid #3B82F6; border-radius: 8px; padding: 10px 14px; margin-bottom: 12px; font-size: 0.78rem; color: #CBD5E1;">
            <b style="color: #93C5FD;">ℹ️ Entity Limitation Notice:</b> Records represent engine bench/onboard diagnostic sensor streams; no vehicle IDs are fabricated.
        </div>
        """, unsafe_allow_html=True)
        df_maint = query_db("""
            SELECT anomaly_id, entity_id, context as operating_rpm, observed_val, 
                   expected_val as safe_envelope, severity, reason, status 
            FROM anomalies WHERE category = 'Vehicle Maintenance' LIMIT 100
        """)
        st.dataframe(df_maint, use_container_width=True, height=400)

    with tab_stop:
        st.markdown("""
        <div class="logi-glass-card" style="padding: 12px 16px; margin-bottom: 12px;">
            <div style="font-size: 0.92rem; font-weight: 700; color: #F8FAFC;">🛑 Category F: Unexpected Vehicle Stoppages</div>
            <div style="font-size: 0.78rem; color: #94A3B8;">Prolonged zero-speed halts (&ge;3 minutes) mid-trip with engine idling at non-terminal locations.</div>
        </div>
        """, unsafe_allow_html=True)
        df_stop = query_db("""
            SELECT anomaly_id, veh_id, trip_id, latitude, longitude, observed_val as stop_duration, 
                   expected_val, severity, reason, status 
            FROM anomalies WHERE category = 'Unexpected Stoppage'
        """)
        st.dataframe(df_stop, use_container_width=True, height=400)

# ==============================================================================
# MODULE 4: INVESTIGATION CENTRE
# ==============================================================================
elif menu == "🔍 4. Investigation Centre":
    render_investigation_centre()

# ==============================================================================
# MODULE 5: RESOLUTION CENTRE
# ==============================================================================
elif menu == "⚙️ 5. Resolution Centre":
    st.markdown("""
    <div class="logi-section-head">
        <div>
            <div class="logi-section-title">
                <span style="color: #10B981;">⚙️</span> Operator Decision-Support &amp; Resolution Centre
            </div>
            <div class="logi-section-sub">
                Execute evidence-backed operational mitigations with atomic pre-execution snapshots and rollback recovery
            </div>
        </div>
        <div style="display: flex; gap: 10px; align-items: center;">
            <span class="pulse-dot"></span>
            <span style="font-size: 0.74rem; color: #6EE7B7; font-family: var(--font-mono); font-weight: 600; letter-spacing: 0.05em;">ATOMIC SNAPSHOT ENGINE</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    tab_res, tab_rollback, tab_audit = st.tabs([
        "1. Action Decision & Simulated Execution",
        "2. Rollback & Recovery Console",
        "3. Audit Log & State Transitions"
    ])

    with tab_res:
        st.markdown("""
        <div style="font-size: 0.94rem; font-weight: 700; color: #F8FAFC; margin-bottom: 10px;">
            🛠️ Interactive Decision-Support Workflow
        </div>
        """, unsafe_allow_html=True)

        # Query Unresolved / Under Investigation Anomalies
        pending_df = query_db("""
            SELECT anomaly_id, category, entity_id, severity, observed_val, reason, status 
            FROM anomalies 
            WHERE status != 'Resolved'
            ORDER BY rowid DESC 
            LIMIT 50
        """)

        # Preserve pre-selected target from Investigation Centre even outside top 50
        target_res_pre = st.session_state.get("active_resolution_id") or st.session_state.get("res_selected_anomaly_id")
        if target_res_pre and not pending_df.empty and target_res_pre not in pending_df["anomaly_id"].values:
            df_pre_res = query_db(
                "SELECT anomaly_id, category, entity_id, severity, observed_val, reason, status FROM anomalies WHERE anomaly_id = ?",
                (target_res_pre,)
            )
            if not df_pre_res.empty:
                pending_df = pd.concat([df_pre_res, pending_df], ignore_index=True)

        if pending_df.empty:
            st.success("🎉 All incidents in the queue are currently resolved or mitigated!")
        else:
            opts = pending_df["anomaly_id"].tolist()
            if "res_selected_anomaly_id" not in st.session_state or st.session_state["res_selected_anomaly_id"] not in opts:
                st.session_state["res_selected_anomaly_id"] = st.session_state.get("active_resolution_id", opts[0])
                if st.session_state["res_selected_anomaly_id"] not in opts:
                    st.session_state["res_selected_anomaly_id"] = opts[0]

            res_labels = dict(zip(pending_df["anomaly_id"], pending_df["category"] + " (" + pending_df["severity"] + ")"))
            sel_anom_id = st.selectbox(
                "Select Incident for Operational Resolution:",
                opts,
                key="res_selected_anomaly_id",
                format_func=lambda x: f"{x} — {res_labels.get(x, '')}"
            )
            st.session_state["active_resolution_id"] = sel_anom_id

            anom_df = query_db("SELECT * FROM anomalies WHERE anomaly_id = ?", (sel_anom_id,))
            if anom_df.empty:
                st.error(f"❌ Incident Record Not Found: Anomaly ID `{sel_anom_id}` does not exist.")
                st.stop()
            anom_info = anom_df.iloc[0].to_dict()
            rca_info = analyze_anomaly(anom_info)
            sev_r = anom_info["severity"]
            badge_r = "badge-critical" if sev_r == "Critical" else ("badge-high" if sev_r == "High" else "badge-medium")
            reason_r = "critical" if sev_r == "Critical" else ("high" if sev_r == "High" else "")

            c_pan1, c_pan2 = st.columns([1.15, 1.25])

            with c_pan1:
                st.markdown(f"""
                <div class="logi-glass-card">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
                        <div style="font-size: 0.94rem; font-weight: 700; color: #F8FAFC;">📋 Incident Dossier</div>
                        <span class="{badge_r}">{sev_r.upper()}</span>
                    </div>
                    <div class="meta-grid" style="grid-template-columns: 1fr 1fr;">
                        <div class="meta-item">
                            <div class="meta-label">Anomaly ID</div>
                            <div class="meta-val-mono">{anom_info['anomaly_id']}</div>
                        </div>
                        <div class="meta-item">
                            <div class="meta-label">Category</div>
                            <div class="meta-val">{anom_info['category']}</div>
                        </div>
                        <div class="meta-item">
                            <div class="meta-label">Affected Entity</div>
                            <div class="meta-val">{anom_info['entity_id']}</div>
                        </div>
                        <div class="meta-item">
                            <div class="meta-label">Evidence Strength</div>
                            <div class="meta-val-mono">{rca_info['evidence_strength'].upper()}</div>
                        </div>
                    </div>
                    <div class="incident-reason-box {reason_r}" style="font-size: 0.82rem; margin-bottom: 10px;">
                        <b>Telemetry Violation:</b> {anom_info['reason']}
                    </div>
                    <div style="font-family: var(--font-mono); font-size: 0.74rem; color: #94A3B8; background: rgba(8, 13, 11, 0.7); padding: 8px 10px; border-radius: 6px; border: 1px solid rgba(255,255,255,0.06);">
                        <b style="color: #6EE7B7;">Evidence:</b> {anom_info['evidence']}
                    </div>
                </div>
                """, unsafe_allow_html=True)

            with c_pan2:
                with st.container(border=True):
                    st.markdown("""
                    <div style="font-size: 0.94rem; font-weight: 700; color: #F8FAFC; margin-bottom: 8px;">
                        🛡️ Corrective Action Authorization
                    </div>
                    """, unsafe_allow_html=True)

                    action_choices = rca_info["recommended_actions"] + ["Custom Operational Directive / Manual Override"]
                    selected_action = st.selectbox("Select Recommended Corrective Action:", action_choices)

                    if selected_action == "Custom Operational Directive / Manual Override":
                        selected_action = st.text_input("Enter Custom Operational Directive:", "")

                    c_op1, c_op2 = st.columns(2)
                    with c_op1:
                        res_status_choice = st.selectbox("Resolution Target State:", ["Resolved", "Mitigated"])
                    with c_op2:
                        operator_name = st.text_input("Operator Authorization ID:", "Dispatcher_Varshitha")
                    op_notes = st.text_area("Operational Justification Notes:", "Evaluated telemetric sensor evidence and approved simulation execution.")

                    confirm_check = st.checkbox("I authorize creating an atomic pre-execution backup and applying this simulated state transition.")

                    if st.button("🚀 Authorize & Execute Simulated Action", type="primary", disabled=not confirm_check, use_container_width=True):
                        res_outcome = apply_resolution(
                            sel_anom_id,
                            selected_action,
                            operator_name,
                            op_notes,
                            res_status_choice
                        )
                        if res_outcome["success"]:
                            st.balloons()
                            st.success(f"✅ State transition verified and applied for `{sel_anom_id}`!")
                            st.info(f"**Pre-Execution Snapshot ID:** `{res_outcome['snapshot_id']}`")
                            st.markdown(f"**Simulated Outcome:** {res_outcome['simulated_outcome']}")
                            st.markdown(f"**Updated Record State:** `{res_outcome['new_state']}`")
                        else:
                            st.error(f"Execution Error: {res_outcome['message']}")

    with tab_rollback:
        st.markdown("""
        <div class="logi-glass-card" style="padding: 12px 16px; margin-bottom: 14px;">
            <div style="font-size: 0.94rem; font-weight: 700; color: #F8FAFC;">⏪ Rollback &amp; Recovery Console</div>
            <div style="font-size: 0.78rem; color: #94A3B8;">Restore backed-up states for any previously executed resolution using atomic SQLite snapshots.</div>
        </div>
        """, unsafe_allow_html=True)

        hist_for_rollback = get_resolution_history()
        active_resolutions = [r for r in hist_for_rollback if r.get("resolution_status") != "Rolled Back" and r.get("snapshot_id")]

        if not active_resolutions:
            st.info("No active resolutions available for rollback.")
        else:
            rb_opts = [f"Res #{r['resolution_id']} | {r['anomaly_id']} | Action: {r['selected_action'][:35]}..." for r in active_resolutions]
            sel_rb_str = st.selectbox("Select Resolution to Roll Back:", rb_opts)
            sel_res_id = int(sel_rb_str.split(" | ")[0].replace("Res #", ""))

            target_res = [r for r in active_resolutions if r['resolution_id'] == sel_res_id][0]

            c_rb1, c_rb2 = st.columns([1, 1])
            with c_rb1:
                st.markdown(f"""
                <div class="logi-glass-card">
                    <div class="telemetry-row"><span class="telemetry-key">Resolution ID</span><span class="telemetry-val" style="color:#6EE7B7;">#{target_res['resolution_id']}</span></div>
                    <div class="telemetry-row"><span class="telemetry-key">Anomaly ID</span><span class="telemetry-val">{target_res['anomaly_id']}</span></div>
                    <div class="telemetry-row"><span class="telemetry-key">Snapshot Reference</span><span class="telemetry-val" style="color:#FCD34D;">{target_res['snapshot_id']}</span></div>
                    <div class="telemetry-row"><span class="telemetry-key">Executed By</span><span class="telemetry-val">{target_res['operator_name']}</span></div>
                    <div class="telemetry-row"><span class="telemetry-key">Executed At</span><span class="telemetry-val">{target_res['executed_at']}</span></div>
                    <div style="margin-top: 8px; font-size: 0.78rem; color: #CBD5E1; background: rgba(8,13,11,0.65); padding: 8px 10px; border-radius: 6px;">
                        <b style="color:#6EE7B7;">Applied Action:</b> {target_res['selected_action']}
                    </div>
                </div>
                """, unsafe_allow_html=True)

            with c_rb2:
                with st.container(border=True):
                    rb_operator = st.text_input("Rollback Operator ID:", "Supervisor_Review")
                    rb_reason = st.text_input("Reason for Rollback:", "Operational audit re-evaluation / false alert correction")

                    if st.button("⚠️ Authorize & Execute Rollback", type="secondary", use_container_width=True):
                        rb_res = rollback_resolution(sel_res_id, rb_operator, rb_reason)
                        if rb_res["success"]:
                            st.success(f"✅ {rb_res['message']}")
                            st.info(f"Anomaly `{rb_res['anomaly_id']}` restored to original status: **{rb_res['restored_status']}**.")
                        else:
                            st.error(f"Rollback failed: {rb_res['message']}")

        st.markdown("<div style='font-size: 0.88rem; font-weight: 700; color: #F8FAFC; margin: 12px 0 8px 0;'>📜 Rollback Audit History</div>", unsafe_allow_html=True)
        rb_history = get_rollbacks_history()
        if rb_history:
            st.dataframe(pd.DataFrame(rb_history), use_container_width=True)
        else:
            st.caption("No rollbacks recorded yet.")

    with tab_audit:
        st.markdown("""
        <div class="logi-glass-card" style="padding: 12px 16px; margin-bottom: 14px;">
            <div style="font-size: 0.94rem; font-weight: 700; color: #F8FAFC;">📜 Resolution Audit Trail &amp; State Machine History</div>
            <div style="font-size: 0.78rem; color: #94A3B8;">Permanent SQLite audit history tracking operator decisions and simulated state transitions.</div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("<div style='font-size: 0.88rem; font-weight: 700; color: #6EE7B7; margin-bottom: 6px;'>1. Executed Resolutions Audit Log</div>", unsafe_allow_html=True)
        all_hist = get_resolution_history()
        if all_hist:
            st.dataframe(pd.DataFrame(all_hist), use_container_width=True)
        else:
            st.caption("No resolution records.")

        st.markdown("<div style='font-size: 0.88rem; font-weight: 700; color: #6EE7B7; margin: 14px 0 6px 0;'>2. Simulated Operational State Transitions</div>", unsafe_allow_html=True)
        sim_trans = get_simulated_updates()
        if sim_trans:
            st.dataframe(pd.DataFrame(sim_trans), use_container_width=True)
        else:
            st.caption("No simulated record transitions.")

# ==============================================================================
# MODULE 6: ANALYTICS & REPORTS
# ==============================================================================
elif menu == "📈 6. Analytics & Reports":
    st.markdown("""
    <div class="logi-section-head">
        <div>
            <div class="logi-section-title">
                <span style="color: #10B981;">📈</span> Fleet Analytics &amp; Operational Reports
            </div>
            <div class="logi-section-sub">
                Quantitative telemetric distributions, mitigation performance, and automated CSV audit exports
            </div>
        </div>
        <div style="display: flex; gap: 10px; align-items: center;">
            <span class="pulse-dot"></span>
            <span style="font-size: 0.74rem; color: #6EE7B7; font-family: var(--font-mono); font-weight: 600; letter-spacing: 0.05em;">QUANTITATIVE ANALYTICS</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    t_deep, t_res_perf, t_export = st.tabs([
        "🔬 Deep-Dive Telemetry Analytics",
        "📊 Resolution Performance",
        "📥 Report Export (CSV/Data)"
    ])

    def _apply_logi_chart_theme(fig, height=340):
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Plus Jakarta Sans", color="#94A3B8", size=11),
            margin=dict(t=32, b=20, l=16, r=16),
            height=height,
            legend=dict(font=dict(color="#CBD5E1", size=11)),
            xaxis=dict(gridcolor="rgba(16, 185, 129, 0.08)", tickfont=dict(color="#CBD5E1")),
            yaxis=dict(gridcolor="rgba(16, 185, 129, 0.08)", tickfont=dict(color="#CBD5E1"))
        )
        return fig

    with t_deep:
        c_a1, c_a2 = st.columns(2)
        with c_a1:
            st.markdown("""
            <div style="font-size: 0.90rem; font-weight: 700; color: #F8FAFC; margin-bottom: 6px;">
                🔧 Engine Coolant Temp vs Lubrication Pressure
            </div>
            """, unsafe_allow_html=True)
            df_m_plot = query_db("SELECT context, observed_val, severity FROM anomalies WHERE category='Vehicle Maintenance' LIMIT 80")
            if not df_m_plot.empty:
                df_m_plot['Oil'] = df_m_plot['observed_val'].str.extract(r'Oil:\s*(\d+\.?\d*)').astype(float)
                df_m_plot['Coolant'] = df_m_plot['observed_val'].str.extract(r'Coolant:\s*(\d+\.?\d*)').astype(float)
                fig_scat = px.scatter(
                    df_m_plot, x='Coolant', y='Oil', color='severity',
                    labels={'Coolant': 'Coolant Temperature (°C)', 'Oil': 'Lubrication Pressure (bar)'},
                    color_discrete_map={"Critical": "#EF4444", "High": "#F59E0B", "Medium": "#EAB308"}
                )
                fig_scat.add_vline(x=88.0, line_dash="dash", line_color="#EF4444", annotation_text="Overheat Warning")
                fig_scat.add_hline(y=1.8, line_dash="dash", line_color="#EF4444", annotation_text="Low Oil Critical")
                _apply_logi_chart_theme(fig_scat)
                st.plotly_chart(fig_scat, use_container_width=True)

        with c_a2:
            st.markdown("""
            <div style="font-size: 0.90rem; font-weight: 700; color: #F8FAFC; margin-bottom: 6px;">
                🏎️ Vehicle Overspeeding Distribution
            </div>
            """, unsafe_allow_html=True)
            df_s_plot = query_db("SELECT entity_id, observed_val, severity FROM anomalies WHERE category='Abnormal Speed'")
            if not df_s_plot.empty:
                df_s_plot['Speed'] = df_s_plot['observed_val'].str.extract(r'(\d+\.?\d*)').astype(float)
                fig_spd_bar = px.histogram(
                    df_s_plot, x='Speed', color='severity', nbins=10,
                    title="Speed Frequency Distribution (km/h)",
                    color_discrete_map={"Critical": "#EF4444", "High": "#F59E0B"}
                )
                fig_spd_bar.add_vline(x=100.0, line_dash="dash", line_color="#10B981", annotation_text="Fleet Limit")
                _apply_logi_chart_theme(fig_spd_bar)
                st.plotly_chart(fig_spd_bar, use_container_width=True)

    with t_res_perf:
        st.markdown("""
        <div style="font-size: 0.92rem; font-weight: 700; color: #F8FAFC; margin-bottom: 10px;">
            📈 Operator Triage &amp; Mitigation Performance
        </div>
        """, unsafe_allow_html=True)
        df_status = query_db("SELECT status, count(*) as count FROM anomalies GROUP BY status")
        c_p1, c_p2 = st.columns(2)
        with c_p1:
            fig_perf = px.pie(
                df_status, values='count', names='status',
                title="Fleet Resolution Progress", hole=0.52,
                color_discrete_sequence=['#F59E0B', '#10B981', '#3B82F6', '#059669']
            )
            _apply_logi_chart_theme(fig_perf, height=320)
            fig_perf.update_traces(marker=dict(line=dict(color='#080D0B', width=2)))
            st.plotly_chart(fig_perf, use_container_width=True)
        with c_p2:
            df_op = query_db("SELECT operator_name, count(*) as resolutions FROM resolutions GROUP BY operator_name")
            if not df_op.empty:
                fig_op = px.bar(
                    df_op, x='operator_name', y='resolutions',
                    title="Operator Authorizations",
                    color_discrete_sequence=['#10B981']
                )
                _apply_logi_chart_theme(fig_op, height=320)
                st.plotly_chart(fig_op, use_container_width=True)
            else:
                st.info("No operator authorizations logged yet.")

    with t_export:
        st.markdown("""
        <div class="logi-glass-card" style="padding: 12px 16px; margin-bottom: 14px;">
            <div style="font-size: 0.94rem; font-weight: 700; color: #F8FAFC;">📥 Export Operational Data &amp; Audit Reports</div>
            <div style="font-size: 0.78rem; color: #94A3B8;">Generate downloadable CSV reports directly from the live SQLite forensic store.</div>
        </div>
        """, unsafe_allow_html=True)

        c_exp1, c_exp2, c_exp3 = st.columns(3)
        with c_exp1:
            df_exp_anom = query_db("SELECT * FROM anomalies LIMIT 5000")
            csv_anom = df_exp_anom.to_csv(index=False).encode('utf-8')
            st.markdown(f"""
            <div class="logi-glass-card" style="margin-bottom: 10px;">
                <div class="meta-label">Dataset 01</div>
                <div style="font-size: 0.92rem; font-weight: 700; color: #F8FAFC; margin: 4px 0;">Detected Anomalies</div>
                <div style="font-size: 0.76rem; color: #94A3B8;">Top {len(df_exp_anom):,} anomaly records with severity, telemetry, and entity context.</div>
            </div>
            """, unsafe_allow_html=True)
            st.download_button(
                "📥 Download Anomalies Report (CSV)",
                data=csv_anom,
                file_name="logiguard_anomalies_report.csv",
                mime="text/csv",
                use_container_width=True
            )
        with c_exp2:
            df_exp_res = query_db("SELECT * FROM resolutions")
            csv_res = df_exp_res.to_csv(index=False).encode('utf-8')
            st.markdown(f"""
            <div class="logi-glass-card" style="margin-bottom: 10px;">
                <div class="meta-label">Dataset 02</div>
                <div style="font-size: 0.92rem; font-weight: 700; color: #F8FAFC; margin: 4px 0;">Resolutions Audit</div>
                <div style="font-size: 0.76rem; color: #94A3B8;">{len(df_exp_res):,} authorized mitigation records with snapshot IDs and timestamps.</div>
            </div>
            """, unsafe_allow_html=True)
            st.download_button(
                "📥 Download Resolutions Audit (CSV)",
                data=csv_res,
                file_name="logiguard_resolutions_audit.csv",
                mime="text/csv",
                use_container_width=True
            )
        with c_exp3:
            df_exp_sim = query_db("SELECT * FROM simulated_records")
            csv_sim = df_exp_sim.to_csv(index=False).encode('utf-8')
            st.markdown(f"""
            <div class="logi-glass-card" style="margin-bottom: 10px;">
                <div class="meta-label">Dataset 03</div>
                <div style="font-size: 0.92rem; font-weight: 700; color: #F8FAFC; margin: 4px 0;">State Transitions</div>
                <div style="font-size: 0.76rem; color: #94A3B8;">{len(df_exp_sim):,} simulated fleet state transitions recorded for recovery.</div>
            </div>
            """, unsafe_allow_html=True)
            st.download_button(
                "📥 Download State Transitions (CSV)",
                data=csv_sim,
                file_name="logiguard_state_transitions.csv",
                mime="text/csv",
                use_container_width=True
            )

# ==============================================================================
# MODULE 7: SYSTEM MONITORING
# ==============================================================================
elif menu == "🐘 7. System Monitoring":
    st.markdown("""
    <div class="logi-section-head">
        <div>
            <div class="logi-section-title">
                <span style="color: #10B981;">🐘</span> Big Data Processing &amp; Hadoop Cluster Monitor
            </div>
            <div class="logi-section-sub">
                Full transparency into Apache Hadoop 3.4.3, HDFS distributed storage, YARN scheduling, and MapReduce Streaming
            </div>
        </div>
        <div style="display: flex; gap: 10px; align-items: center;">
            <span class="pulse-dot"></span>
            <span style="font-size: 0.74rem; color: #6EE7B7; font-family: var(--font-mono); font-weight: 600; letter-spacing: 0.05em;">HADOOP 3.4.3 • YARN</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    c_h1, c_h2, c_h3 = st.columns(3)
    with c_h1:
        st.markdown("""
        <div class="topo-card">
            <div class="topo-card-title">🐘 Hadoop Cluster Topology</div>
            <div class="telemetry-row"><span class="telemetry-key">Cluster</span><span class="telemetry-val">Hadoop-Ubuntu (Single)</span></div>
            <div class="telemetry-row"><span class="telemetry-key">Distribution</span><span class="telemetry-val" style="color:#6EE7B7;">Apache Hadoop 3.4.3</span></div>
            <div class="telemetry-row"><span class="telemetry-key">Java Runtime</span><span class="telemetry-val">OpenJDK 11.0.26</span></div>
            <div class="telemetry-row"><span class="telemetry-key">HDFS Capacity</span><span class="telemetry-val">11.21 GB</span></div>
            <div class="telemetry-row"><span class="telemetry-key">HDFS Remaining</span><span class="telemetry-val" style="color:#34D399;">3.37 GB</span></div>
            <div class="telemetry-row"><span class="telemetry-key">Live DataNodes</span><span class="telemetry-val">1 (localhost:9866)</span></div>
            <div class="telemetry-row"><span class="telemetry-key">Corrupted Blocks</span><span class="telemetry-val" style="color:#10B981;">0</span></div>
        </div>
        """, unsafe_allow_html=True)
    with c_h2:
        st.markdown("""
        <div class="topo-card">
            <div class="topo-card-title">⚡ YARN Resource Scheduling</div>
            <div class="telemetry-row"><span class="telemetry-key">ResourceManager</span><span class="telemetry-val" style="color:#34D399;">Active (0.0.0.0:8032)</span></div>
            <div class="telemetry-row"><span class="telemetry-key">NodeManager</span><span class="telemetry-val" style="color:#34D399;">Active (0.0.0.0:8042)</span></div>
            <div class="telemetry-row"><span class="telemetry-key">Scheduler</span><span class="telemetry-val">CapacityScheduler</span></div>
            <div class="telemetry-row"><span class="telemetry-key">Active Containers</span><span class="telemetry-val">0 (Idle)</span></div>
            <div class="telemetry-row"><span class="telemetry-key">Completed Jobs</span><span class="telemetry-val" style="color:#6EE7B7;">3 Streaming Jobs</span></div>
            <div class="telemetry-row"><span class="telemetry-key">Execution Rate</span><span class="telemetry-val" style="color:#10B981;">100% Succeeded</span></div>
        </div>
        """, unsafe_allow_html=True)
    with c_h3:
        st.markdown("""
        <div class="topo-card">
            <div class="topo-card-title">📦 MapReduce Streaming Config</div>
            <div class="telemetry-row"><span class="telemetry-key">Streaming JAR</span><span class="telemetry-val">hadoop-streaming-3.4.3</span></div>
            <div class="telemetry-row"><span class="telemetry-key">HDFS Workspace</span><span class="telemetry-val" style="color:#6EE7B7;">/bdtdataset</span></div>
            <div class="telemetry-row"><span class="telemetry-key">Input Storage</span><span class="telemetry-val">/bdtdataset/input</span></div>
            <div class="telemetry-row"><span class="telemetry-key">Output Storage</span><span class="telemetry-val">/bdtdataset/output</span></div>
            <div class="telemetry-row"><span class="telemetry-key">VM Connection</span><span class="telemetry-val">SSH (127.0.0.1:2222)</span></div>
            <div class="telemetry-row"><span class="telemetry-key">Cluster User</span><span class="telemetry-val">varshithar306</span></div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='height: 18px;'></div>", unsafe_allow_html=True)
    st.markdown("""
    <div style="font-size: 0.94rem; font-weight: 700; color: #F8FAFC; margin-bottom: 10px;">
        📁 Distributed HDFS File System Explorer
    </div>
    """, unsafe_allow_html=True)

    if st.button("🔄 Refresh Live HDFS Telemetry via SSH"):
        res_h = run_ssh_command(f"{config.HADOOP_HOME}/bin/hdfs dfs -ls -h /bdtdataset/input && echo '--- OUTPUTS ---' && {config.HADOOP_HOME}/bin/hdfs dfs -ls -h /bdtdataset/output/*")
        if res_h["returncode"] == 0:
            st.text_area("Live HDFS Listing:", res_h["stdout"], height=220)
        else:
            st.error(f"Error querying HDFS: {res_h['stderr']}")
    else:
        st.text_area("HDFS Distributed Storage Layout:", """
Found 3 items
-rw-r--r--   1 varshithar306 supergroup     11.8 M /bdtdataset/input/gps_clean.tsv
-rw-r--r--   1 varshithar306 supergroup      1.1 M /bdtdataset/input/maintenance_clean.tsv
-rw-r--r--   1 varshithar306 supergroup     19.9 M /bdtdataset/input/route_clean.tsv
--- OUTPUTS ---
-rw-r--r--   1 varshithar306 supergroup     22.6 K /bdtdataset/output/gps_results/part-00000
-rw-r--r--   1 varshithar306 supergroup      3.7 M /bdtdataset/output/maint_results/part-00000
-rw-r--r--   1 varshithar306 supergroup      9.3 M /bdtdataset/output/route_results/part-00000
        """, height=200)

    st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)
    st.markdown("""
    <div style="font-size: 0.94rem; font-weight: 700; color: #F8FAFC; margin-bottom: 10px;">
        🔄 End-to-End Big Data Architecture Flow
    </div>
    <pre class="arch-pipeline-box">RAW DATASETS (Windows bdtdataset)
      &darr;
PREPROCESSING PIPELINE (Pandas / TSV Normalization)
      &darr;
VIRTUALBOX SHARED FOLDER (/mnt/bdtdataset)
      &darr;
DISTRIBUTED STORAGE (HDFS: /bdtdataset/input)
      &darr;
HADOOP MAPREDUCE STREAMING (Python Mappers &amp; Reducers via YARN)
      &#9500;&#9472;&#9472; Job 1: Route &amp; Delays (route_clean.tsv &rarr; 34,165 anomalies)
      &#9500;&#9472;&#9472; Job 2: Maintenance Health (maintenance_clean.tsv &rarr; 11,824 anomalies)
      &#9492;&#9472;&#9472; Job 3: GPS Telemetry (gps_clean.tsv &rarr; 78 anomalies)
      &darr;
HDFS OUTPUT &amp; RESULTS INGESTION (/bdtdataset/output &rarr; SQLite DB)
      &darr;
LOGIGUARD DECISION SUPPORT &amp; RESOLUTION PLATFORM (Streamlit)
      &#9500;&#9472;&#9472; Command Centre (KPIs &amp; Alert Triage)
      &#9500;&#9472;&#9472; Fleet Map (Interactive Folium Geographic Visualizer)
      &#9500;&#9472;&#9472; Investigation Centre (Evidence &amp; Root-Cause Hypotheses)
      &#9500;&#9472;&#9472; Resolution Centre (Pre-execution Snapshot, Execution &amp; Rollback)
      &#9492;&#9472;&#9472; Analytics &amp; Reports (Exportable Operational Data)</pre>
    """, unsafe_allow_html=True)
