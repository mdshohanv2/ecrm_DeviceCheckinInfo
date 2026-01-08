import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

st.set_page_config(page_title="Field Force Analytics Dashboard", layout="wide")

st.title("📊 Field Force Analytics Dashboard")
st.markdown("*Comprehensive analysis of field activities, productivity, and compliance*")

# ==============================
# CONFIGURATION
# ==============================
AUTHORIZED_MODELS = {"SM-T295", "Walpad10HProMax"}

RA_KEYWORDS = [
    "br", "brand promoter", "brand promotor", "cycle",
    "cycle r.a", "cycle ra", "interim ra",
    "retailer assistant", "retail assistant", "ra"
]

SUP_KEYWORDS = [
    "cycle sup", "fixed sup", "fixed supervisor",
    "sup", "supervisor"
]

# ==============================
# HELPERS
# ==============================
def normalize_role(designation: str):
    if pd.isna(designation):
        return "Unknown"
    
    d = designation.strip().lower()
    
    for k in SUP_KEYWORDS:
        if k in d:
            return "SUP"
    
    for k in RA_KEYWORDS:
        if k in d:
            return "RA"
    
    return "Other"


def is_unauthorized(model):
    if pd.isna(model) or model == "":
        return None  # Missing data
    return model not in AUTHORIZED_MODELS


@st.cache_data
def prepare_dataframe(df: pd.DataFrame):
    df = df.copy()
    
    # Clean up empty rows
    df = df.dropna(how='all')
    
    # Normalize role
    df["role"] = df["designation"].apply(normalize_role)
    
    # Device authorization status
    df["unauthorized"] = df["device_models"].apply(is_unauthorized)
    df["device_status"] = df["unauthorized"].apply(
        lambda x: "Unauthorized" if x == True else ("Authorized" if x == False else "Missing Data")
    )
    
    # Parse date and time
    df["check_date"] = pd.to_datetime(df["check_date"], format="%d-%m-%Y", errors="coerce")
    df["check_time_parsed"] = pd.to_datetime(df["check_time"], format="%H:%M:%S", errors="coerce")
    df["hour"] = df["check_time_parsed"].dt.hour
    df["day_of_week"] = df["check_date"].dt.day_name()
    
    # Extract campaign count
    df["campaign_count"] = df["assigned_campaigns"].apply(
        lambda x: len(str(x).split(",")) if pd.notna(x) and str(x).strip() != "" else 0
    )
    
    return df


def download_button(df, filename, label="Download CSV"):
    csv = df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label=label,
        data=csv,
        file_name=filename,
        mime="text/csv"
    )

# ==============================
# FILE UPLOAD
# ==============================
uploaded_file = st.file_uploader(
    "📁 Upload CSV or Excel file",
    type=["csv", "xlsx", "xls"]
)

if not uploaded_file:
    st.info("👆 Please upload a file to begin analysis")
    st.stop()

# Load data
if uploaded_file.name.endswith(".csv"):
    raw_df = pd.read_csv(uploaded_file)
else:
    raw_df = pd.read_excel(uploaded_file)

df = prepare_dataframe(raw_df)

# ==============================
# SIDEBAR FILTERS
# ==============================
st.sidebar.header("🔍 Filters")

# Date range filter
if df["check_date"].notna().any():
    min_date = df["check_date"].min()
    max_date = df["check_date"].max()
    
    date_range = st.sidebar.date_input(
        "Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )
    
    if len(date_range) == 2:
        df = df[(df["check_date"] >= pd.Timestamp(date_range[0])) & 
                (df["check_date"] <= pd.Timestamp(date_range[1]))]

# Region filter
regions = ["All"] + sorted(df["assigned_regions"].dropna().unique().tolist())
selected_region = st.sidebar.selectbox("Region", regions)
if selected_region != "All":
    df = df[df["assigned_regions"] == selected_region]

# Role filter
roles = ["All"] + sorted(df["role"].unique().tolist())
selected_role = st.sidebar.selectbox("Role", roles)
if selected_role != "All":
    df = df[df["role"] == selected_role]

st.sidebar.markdown("---")
st.sidebar.metric("Total Records", len(df))

# ==============================
# MAIN DASHBOARD
# ==============================

# Tab navigation
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "📈 Overview", 
    "👥 Productivity", 
    "🗺️ Geographic", 
    "📱 Device Compliance",
    "🎯 Campaign Analysis",
    "⏰ Time Patterns"
])

# ==============================
# TAB 1: OVERVIEW
# ==============================
with tab1:
    st.header("Executive Summary")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Check-ins", f"{len(df):,}")
    
    with col2:
        unique_users = df["username"].nunique()
        st.metric("Active Users", f"{unique_users:,}")
    
    with col3:
        avg_checkins = len(df) / unique_users if unique_users > 0 else 0
        st.metric("Avg Check-ins/User", f"{avg_checkins:.1f}")
    
    with col4:
        unique_territories = df["assigned_territories"].nunique()
        st.metric("Territories Covered", f"{unique_territories:,}")
    
    st.markdown("---")
    
    # Role distribution
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Check-ins by Role")
        role_counts = df["role"].value_counts().reset_index()
        role_counts.columns = ["Role", "Count"]
        
        fig = px.pie(role_counts, values="Count", names="Role", 
                     color_discrete_sequence=px.colors.qualitative.Set3)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("Device Compliance Status")
        device_status_counts = df["device_status"].value_counts().reset_index()
        device_status_counts.columns = ["Status", "Count"]
        
        colors = {"Authorized": "#2ecc71", "Unauthorized": "#e74c3c", "Missing Data": "#95a5a6"}
        fig = px.pie(device_status_counts, values="Count", names="Status",
                     color="Status", color_discrete_map=colors)
        st.plotly_chart(fig, use_container_width=True)
    
    # Daily trend
    st.subheader("Daily Check-in Trend")
    daily_trend = df.groupby("check_date").size().reset_index(name="count")
    fig = px.line(daily_trend, x="check_date", y="count", 
                  markers=True, title="Check-ins Over Time")
    fig.update_layout(xaxis_title="Date", yaxis_title="Number of Check-ins")
    st.plotly_chart(fig, use_container_width=True)

# ==============================
# TAB 2: PRODUCTIVITY
# ==============================
with tab2:
    st.header("Field Force Productivity Analysis")
    
    # Top performers
    st.subheader("🏆 Top 20 Most Active Users")
    user_activity = df.groupby("username").agg({
        "username": "count",
        "assigned_regions": "first",
        "assigned_areas": "first",
        "role": "first"
    }).rename(columns={"username": "check_ins"}).reset_index()
    user_activity = user_activity.sort_values("check_ins", ascending=False).head(20)
    
    fig = px.bar(user_activity, x="check_ins", y="username", orientation="h",
                 color="role", title="Top 20 Users by Check-in Count",
                 labels={"check_ins": "Check-ins", "username": "User"})
    fig.update_layout(height=600)
    st.plotly_chart(fig, use_container_width=True)
    
    download_button(user_activity, "top_performers.csv", "Download Top Performers")
    
    st.markdown("---")
    
    # Activity distribution
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Check-in Distribution")
        activity_bins = [0, 1, 5, 10, 20, 50, 1000]
        activity_labels = ["1", "2-5", "6-10", "11-20", "21-50", "50+"]
        
        user_checkins = df.groupby("username").size()
        user_checkins_binned = pd.cut(user_checkins, bins=activity_bins, labels=activity_labels)
        distribution = user_checkins_binned.value_counts().sort_index().reset_index()
        distribution.columns = ["Check-in Range", "Number of Users"]
        
        fig = px.bar(distribution, x="Check-in Range", y="Number of Users",
                     title="User Activity Distribution")
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("Role-wise Performance")
        role_performance = df.groupby("role").agg({
            "username": "nunique",
            "role": "count"
        }).rename(columns={"username": "unique_users", "role": "total_checkins"}).reset_index()
        role_performance["avg_checkins_per_user"] = (
            role_performance["total_checkins"] / role_performance["unique_users"]
        ).round(2)
        
        st.dataframe(role_performance, use_container_width=True)

# ==============================
# TAB 3: GEOGRAPHIC ANALYSIS
# ==============================
with tab3:
    st.header("Geographic Coverage Analysis")
    
    # Regional performance
    st.subheader("Regional Activity Summary")
    
    regional_summary = df.groupby("assigned_regions").agg({
        "username": "nunique",
        "assigned_regions": "count",
        "assigned_areas": "nunique",
        "assigned_territories": "nunique"
    }).rename(columns={
        "username": "Unique Users",
        "assigned_regions": "Total Check-ins",
        "assigned_areas": "Areas Covered",
        "assigned_territories": "Territories Covered"
    }).reset_index()
    regional_summary.columns = ["Region", "Unique Users", "Total Check-ins", "Areas Covered", "Territories Covered"]
    regional_summary = regional_summary.sort_values("Total Check-ins", ascending=False)
    
    st.dataframe(regional_summary, use_container_width=True)
    download_button(regional_summary, "regional_summary.csv")
    
    st.markdown("---")
    
    # Visualizations
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Check-ins by Region")
        fig = px.bar(regional_summary, x="Region", y="Total Check-ins",
                     color="Total Check-ins", color_continuous_scale="Blues")
        fig.update_layout(xaxis_tickangle=-45)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("Area-wise Activity")
        area_activity = df.groupby("assigned_areas").size().reset_index(name="count")
        area_activity = area_activity.sort_values("count", ascending=False).head(15)
        
        fig = px.bar(area_activity, x="assigned_areas", y="count",
                     title="Top 15 Areas by Check-ins")
        fig.update_layout(xaxis_tickangle=-45, xaxis_title="Area", yaxis_title="Check-ins")
        st.plotly_chart(fig, use_container_width=True)
    
    # Territory heatmap
    st.subheader("Territory Coverage Heatmap")
    territory_data = df.groupby(["assigned_regions", "assigned_territories"]).size().reset_index(name="count")
    
    fig = px.density_heatmap(territory_data, x="assigned_territories", y="assigned_regions", 
                             z="count", color_continuous_scale="YlOrRd",
                             title="Check-in Intensity by Region and Territory")
    fig.update_layout(height=500)
    st.plotly_chart(fig, use_container_width=True)

# ==============================
# TAB 4: DEVICE COMPLIANCE
# ==============================
with tab4:
    st.header("Device Compliance & Technology Analysis")
    
    # Compliance metrics
    col1, col2, col3 = st.columns(3)
    
    authorized_count = (df["device_status"] == "Authorized").sum()
    unauthorized_count = (df["device_status"] == "Unauthorized").sum()
    missing_count = (df["device_status"] == "Missing Data").sum()
    total = len(df)
    
    with col1:
        compliance_rate = (authorized_count / total * 100) if total > 0 else 0
        st.metric("Compliance Rate", f"{compliance_rate:.1f}%", 
                  delta=f"{authorized_count:,} authorized")
    
    with col2:
        violation_rate = (unauthorized_count / total * 100) if total > 0 else 0
        st.metric("Violation Rate", f"{violation_rate:.1f}%",
                  delta=f"{unauthorized_count:,} unauthorized", delta_color="inverse")
    
    with col3:
        missing_rate = (missing_count / total * 100) if total > 0 else 0
        st.metric("Missing Device Data", f"{missing_rate:.1f}%",
                  delta=f"{missing_count:,} records")
    
    st.markdown("---")
    
    # Device model distribution
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Device Model Distribution")
        device_models = df["device_models"].value_counts().reset_index()
        device_models.columns = ["Model", "Count"]
        device_models = device_models.head(10)
        
        fig = px.bar(device_models, x="Model", y="Count",
                     title="Top 10 Device Models")
        fig.update_layout(xaxis_tickangle=-45)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("Device Brand Distribution")
        device_brands = df["device_brands"].value_counts().reset_index()
        device_brands.columns = ["Brand", "Count"]
        
        fig = px.pie(device_brands, values="Count", names="Brand",
                     title="Device Brands in Use")
        st.plotly_chart(fig, use_container_width=True)
    
    # Unauthorized users detail
    st.subheader("⚠️ Users with Unauthorized Devices")
    unauthorized_users = df[df["device_status"] == "Unauthorized"].groupby(
        ["username", "assigned_regions", "assigned_areas", "role", "device_models"]
    ).size().reset_index(name="violation_count")
    unauthorized_users = unauthorized_users.sort_values("violation_count", ascending=False)
    
    st.dataframe(unauthorized_users, use_container_width=True)
    download_button(unauthorized_users, "unauthorized_devices.csv", "Download Violations Report")
    
    # Missing device data
    st.subheader("📋 Users with Missing Device Information")
    missing_device_users = df[df["device_status"] == "Missing Data"].groupby(
        ["username", "assigned_regions", "assigned_areas", "role"]
    ).size().reset_index(name="missing_count")
    missing_device_users = missing_device_users.sort_values("missing_count", ascending=False)
    
    st.dataframe(missing_device_users, use_container_width=True)
    download_button(missing_device_users, "missing_device_data.csv", "Download Missing Data Report")

# ==============================
# TAB 5: CAMPAIGN ANALYSIS
# ==============================
with tab5:
    st.header("Campaign Performance Analysis")
    
    # Campaign metrics
    col1, col2, col3 = st.columns(3)
    
    with col1:
        total_campaigns = df["assigned_campaigns"].dropna().apply(
            lambda x: len(str(x).split(","))
        ).sum()
        st.metric("Total Campaign Assignments", f"{total_campaigns:,}")
    
    with col2:
        avg_campaigns = df["campaign_count"].mean()
        st.metric("Avg Campaigns per Check-in", f"{avg_campaigns:.1f}")
    
    with col3:
        multi_campaign_users = (df.groupby("username")["campaign_count"].max() > 1).sum()
        st.metric("Multi-Campaign Users", f"{multi_campaign_users:,}")
    
    st.markdown("---")
    
    # Extract individual campaigns
    st.subheader("Top Campaigns by Engagement")
    
    all_campaigns = []
    for campaigns in df["assigned_campaigns"].dropna():
        campaign_list = [c.strip() for c in str(campaigns).split(",")]
        all_campaigns.extend(campaign_list)
    
    campaign_df = pd.DataFrame(all_campaigns, columns=["Campaign"])
    campaign_counts = campaign_df["Campaign"].value_counts().reset_index()
    campaign_counts.columns = ["Campaign", "Check-ins"]
    campaign_counts = campaign_counts.head(20)
    
    fig = px.bar(campaign_counts, x="Check-ins", y="Campaign", orientation="h",
                 title="Top 20 Campaigns by Check-in Count")
    fig.update_layout(height=600)
    st.plotly_chart(fig, use_container_width=True)
    
    download_button(campaign_counts, "campaign_performance.csv")
    
    # Campaign participation by role
    st.subheader("Campaign Participation by Role")
    role_campaign = df.groupby("role")["campaign_count"].agg(["mean", "sum", "count"]).reset_index()
    role_campaign.columns = ["Role", "Avg Campaigns", "Total Campaigns", "Check-ins"]
    
    st.dataframe(role_campaign, use_container_width=True)

# ==============================
# TAB 6: TIME PATTERNS
# ==============================
with tab6:
    st.header("Time-based Activity Patterns")
    
    # Hour distribution
    st.subheader("Check-ins by Hour of Day")
    hourly_data = df.groupby("hour").size().reset_index(name="count")
    
    fig = px.bar(hourly_data, x="hour", y="count",
                 title="Activity Distribution Throughout the Day",
                 labels={"hour": "Hour of Day", "count": "Number of Check-ins"})
    fig.update_xaxes(tickmode='linear', tick0=0, dtick=1)
    st.plotly_chart(fig, use_container_width=True)
    
    # Day of week
    st.subheader("Check-ins by Day of Week")
    day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    dow_data = df["day_of_week"].value_counts().reindex(day_order, fill_value=0).reset_index()
    dow_data.columns = ["Day", "Count"]
    
    fig = px.bar(dow_data, x="Day", y="Count",
                 title="Weekly Activity Pattern",
                 color="Count", color_continuous_scale="Viridis")
    st.plotly_chart(fig, use_container_width=True)
    
    # Heatmap: Day vs Hour
    st.subheader("Activity Heatmap: Day × Hour")
    heatmap_data = df.groupby(["day_of_week", "hour"]).size().reset_index(name="count")
    heatmap_pivot = heatmap_data.pivot(index="day_of_week", columns="hour", values="count").fillna(0)
    heatmap_pivot = heatmap_pivot.reindex(day_order)
    
    fig = px.imshow(heatmap_pivot, 
                    labels=dict(x="Hour of Day", y="Day of Week", color="Check-ins"),
                    x=heatmap_pivot.columns,
                    y=heatmap_pivot.index,
                    color_continuous_scale="YlOrRd",
                    title="Check-in Intensity by Day and Hour")
    st.plotly_chart(fig, use_container_width=True)
    
    # Peak activity times
    st.subheader("📊 Peak Activity Insights")
    
    col1, col2 = st.columns(2)
    
    with col1:
        peak_hour = hourly_data.loc[hourly_data["count"].idxmax(), "hour"]
        peak_hour_count = hourly_data["count"].max()
        st.info(f"**Peak Hour:** {int(peak_hour)}:00 with {int(peak_hour_count)} check-ins")
    
    with col2:
        peak_day = dow_data.loc[dow_data["Count"].idxmax(), "Day"]
        peak_day_count = dow_data["Count"].max()
        st.info(f"**Peak Day:** {peak_day} with {int(peak_day_count)} check-ins")

# ==============================
# FOOTER
# ==============================
st.markdown("---")
st.caption("📊 Field Force Analytics Dashboard | Generated with Streamlit")
