import streamlit as st
import pandas as pd
import numpy as np

st.set_page_config(page_title="Device Compliance Report", layout="wide")

st.title("📱 Device Compliance Report")
st.markdown("*Analysis of unauthorized device usage and missing device data*")

# ==============================
# CONFIGURATION
# ==============================
AUTHORIZED_MODELS = {"SM-T295", "Walpad10HProMax"}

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
    df = pd.read_csv(uploaded_file)
else:
    df = pd.read_excel(uploaded_file)

# Clean empty rows
df = df.dropna(how='all')

# ==============================
# SIDEBAR FILTERS
# ==============================
st.sidebar.header("🔍 Filters")

# Toggle: Region-wise or Area-wise
view_mode = st.sidebar.radio(
    "View Mode",
    options=["Area-wise", "Region-wise"],
    horizontal=True
)

# Set grouping column based on toggle
group_col = "assigned_areas" if view_mode == "Area-wise" else "assigned_regions"

# Designation filter with checkboxes
all_designations = sorted(df['designation'].dropna().unique().tolist())

# Initialize session state
if 'selected_designations' not in st.session_state:
    st.session_state.selected_designations = all_designations.copy()

# Select All / Clear All buttons
col1, col2 = st.sidebar.columns(2)
with col1:
    if st.button("✅ Select All"):
        st.session_state.selected_designations = all_designations.copy()
with col2:
    if st.button("❌ Clear All"):
        st.session_state.selected_designations = []

st.sidebar.markdown("**Filter by Designation:**")

# Create checkboxes for each designation
designation_filter = []
for designation in all_designations:
    is_checked = designation in st.session_state.selected_designations
    if st.sidebar.checkbox(designation, value=is_checked, key=f"cb_{designation}"):
        designation_filter.append(designation)

# Update session state
st.session_state.selected_designations = designation_filter

# Apply designation filter
if len(designation_filter) > 0:
    filtered_df = df[df['designation'].isin(designation_filter)]
else:
    filtered_df = df.copy()

st.sidebar.markdown("---")
st.sidebar.metric("Total Records", len(filtered_df))
st.sidebar.metric("Filtered Records", len(filtered_df))

# ==============================
# HELPER FUNCTIONS
# ==============================
def is_unauthorized(model):
    if pd.isna(model) or model == "":
        return False
    return model not in AUTHORIZED_MODELS

def is_blank_device_id(device_id):
    return pd.isna(device_id) or str(device_id).strip() == ""

# Add computed columns
filtered_df['is_unauthorized'] = filtered_df['device_models'].apply(is_unauthorized)
filtered_df['is_blank_device_id'] = filtered_df['device_ids'].apply(is_blank_device_id)

# ==============================
# TABLE 1: Area/Region Summary
# ==============================
st.header(f"📊 Table 1: {view_mode} - Unauthorized Device Summary")

table1_data = []

for area in filtered_df[group_col].dropna().unique():
    area_df = filtered_df[filtered_df[group_col] == area]
    
    # Count unique users in this area
    total_users = area_df['username'].nunique()
    
    # Count unique users who used unauthorized devices
    unauthorized_users = area_df[area_df['is_unauthorized']]['username'].nunique()
    
    # Calculate percentage
    percentage = (unauthorized_users / total_users * 100) if total_users > 0 else 0
    
    table1_data.append({
        group_col: area,
        'Total Unique Users': total_users,
        'Users with Unauthorized Devices': unauthorized_users,
        'Percentage (%)': round(percentage, 2)
    })

table1_df = pd.DataFrame(table1_data).sort_values('Users with Unauthorized Devices', ascending=False)
st.dataframe(table1_df, use_container_width=True)

# Download button
csv1 = table1_df.to_csv(index=False).encode('utf-8')
st.download_button(
    label="📥 Download Table 1",
    data=csv1,
    file_name=f"table1_{view_mode.lower()}_summary.csv",
    mime="text/csv"
)

st.markdown("---")

# ==============================
# TABLE 2: User-level Unauthorized Usage
# ==============================
st.header(f"📊 Table 2: {view_mode} - User-level Unauthorized Device Usage")

# Slider for threshold
threshold = st.slider(
    f"Show only users with unauthorized check-ins >",
    min_value=1,
    max_value=50,
    value=10,
    step=1
)

table2_data = []

for area in filtered_df[group_col].dropna().unique():
    area_df = filtered_df[filtered_df[group_col] == area]
    
    # Get users who used unauthorized devices
    unauthorized_df = area_df[area_df['is_unauthorized']]
    
    for username in unauthorized_df['username'].unique():
        user_df = unauthorized_df[unauthorized_df['username'] == username]
        unauthorized_count = len(user_df)
        
        # Get designation (first occurrence)
        designation = user_df['designation'].iloc[0] if len(user_df) > 0 else ""
        
        table2_data.append({
            group_col: area,
            'Username': username,
            'Designation': designation,
            'Unauthorized Check-ins': unauthorized_count
        })

table2_df = pd.DataFrame(table2_data)

# Apply threshold filter
table2_df_filtered = table2_df[table2_df['Unauthorized Check-ins'] > threshold].sort_values(
    ['Unauthorized Check-ins', group_col], 
    ascending=[False, True]
)

st.dataframe(table2_df_filtered, use_container_width=True)

# Download button
csv2 = table2_df_filtered.to_csv(index=False).encode('utf-8')
st.download_button(
    label="📥 Download Table 2",
    data=csv2,
    file_name=f"table2_{view_mode.lower()}_user_violations.csv",
    mime="text/csv"
)

st.markdown("---")

# ==============================
# TABLE 3: Missing Device ID
# ==============================
st.header(f"📊 Table 3: {view_mode} - Missing Device ID")

table3_data = []

for area in filtered_df[group_col].dropna().unique():
    area_df = filtered_df[filtered_df[group_col] == area]
    
    # Get users with blank device IDs
    blank_df = area_df[area_df['is_blank_device_id']]
    
    for username in blank_df['username'].unique():
        user_df = blank_df[blank_df['username'] == username]
        blank_count = len(user_df)
        
        # Get designation (first occurrence)
        designation = user_df['designation'].iloc[0] if len(user_df) > 0 else ""
        
        table3_data.append({
            group_col: area,
            'Username': username,
            'Designation': designation,
            'Blank Device ID Count': blank_count
        })

table3_df = pd.DataFrame(table3_data).sort_values(
    ['Blank Device ID Count', group_col], 
    ascending=[False, True]
)

st.dataframe(table3_df, use_container_width=True)

# Download button
csv3 = table3_df.to_csv(index=False).encode('utf-8')
st.download_button(
    label="📥 Download Table 3",
    data=csv3,
    file_name=f"table3_{view_mode.lower()}_missing_device_id.csv",
    mime="text/csv"
)

# ==============================
# FOOTER
# ==============================
st.markdown("---")
st.caption("📊 Device Compliance Report | Generated with Streamlit")
