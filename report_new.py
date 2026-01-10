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
col_v1, col_v2 = st.sidebar.columns(2)
with col_v1:
    view_mode = st.radio(
        "View Mode",
        options=["Area-wise", "Region-wise"],
    )
with col_v2:
    device_filter = st.radio(
        "Device Filter",
        options=["All", "Authorized", "Unauthorized"],
    )

# Set grouping column based on toggle
group_col = "assigned_areas" if view_mode == "Area-wise" else "assigned_regions"

# Designation filter with checkboxes
# ... (rest of the designation logic)
all_designations = sorted(df['designation'].dropna().unique().tolist())

# Initialize session state (continued)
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

# Scrollable container for checkboxes
with st.sidebar.container(height=400):
    # Create checkboxes for each designation
    designation_filter = []
    for designation in all_designations:
        is_checked = designation in st.session_state.selected_designations
        if st.checkbox(designation, value=is_checked, key=f"cb_{designation}"):
            designation_filter.append(designation)

# Update session state
st.session_state.selected_designations = designation_filter

# Apply filters
filtered_df = df[df['designation'].isin(designation_filter)].copy()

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

# Apply Device Filter
if device_filter == "Authorized":
    filtered_df = filtered_df[~filtered_df['is_unauthorized']]
elif device_filter == "Unauthorized":
    filtered_df = filtered_df[filtered_df['is_unauthorized']]

# ==============================
# OVERVIEW SECTION & TABLES
# ==============================
if len(filtered_df) == 0:
    st.warning("⚠️ No data available for the selected designations. Please select at least one designation from the sidebar to view the report.")
else:
    # ==============================
    # TABBED INTERFACE
    # ==============================
    tab1, tab2 = st.tabs(["📋 Compliance Report", "🤝 Device Sharing Audit"])

    with tab1:
        # ==============================
        # OVERVIEW SECTION
        # ==============================
        st.header("📊 Overview")

        col1, col2, col3 = st.columns(3)

        with col1:
            total_unique_users = filtered_df['username'].nunique()
            st.metric(
                label="👥 Total Unique Users",
                value=f"{total_unique_users:,}",
                help="Total unique users based on selected designations"
            )
            st.caption(f"You have **{total_unique_users:,}** different people (usernames) in your data")

        with col2:
            users_with_unauthorized = filtered_df[filtered_df['is_unauthorized']]['username'].nunique()
            unauthorized_percentage = (users_with_unauthorized / total_unique_users * 100) if total_unique_users > 0 else 0
            st.metric(
                label="⚠️ Users with Unauthorized Devices",
                value=f"{users_with_unauthorized:,}",
                delta=f"{unauthorized_percentage:.1f}%",
                delta_color="inverse",
                help="Unique users who used unauthorized device models"
            )
            if users_with_unauthorized > 0:
                ratio = round(total_unique_users / users_with_unauthorized)
                st.caption(f"Out of **{total_unique_users:,}** users, **{users_with_unauthorized:,}** people used devices that are NOT SM-T295 or Walpad10HProMax. Meaning: About **1 in every {ratio}** users is using wrong device")
            else:
                st.caption("No unauthorized device usage detected")

        with col3:
            users_with_missing_ids = filtered_df[filtered_df['is_blank_device_id']]['username'].nunique()
            missing_percentage = (users_with_missing_ids / total_unique_users * 100) if total_unique_users > 0 else 0
            st.metric(
                label="🔍 Users with Missing Device IDs",
                value=f"{users_with_missing_ids:,}",
                delta=f"{missing_percentage:.1f}%",
                delta_color="inverse",
                help="Unique users with blank device_ids"
            )
            if users_with_missing_ids > 0:
                ratio = round(total_unique_users / users_with_missing_ids)
                st.caption(f"Out of **{total_unique_users:,}** users, **{users_with_missing_ids:,}** people have blank/empty device_ids column. Meaning: About **1 in every {ratio}** users has no device tracking")
            else:
                st.caption("No missing device IDs detected")

        st.markdown("---")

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

        if table1_data:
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
        else:
            st.info("No data to display in Table 1")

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

        if table2_data:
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
        else:
            st.info("No unauthorized users found for Table 2")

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

        if table3_data:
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
        else:
            st.info("No users with missing device IDs found for Table 3")

    with tab2:
        # ==============================
        # DEVICE SHARING AUDIT
        # ==============================
        st.header("🤝 Device Sharing Audit")
        st.markdown("Analyzing instances where multiple users used the same device on the same day.")

        # Filter out rows with blank device IDs for this audit
        audit_df = filtered_df[~filtered_df['is_blank_device_id']].copy()

        # Group by Date and Device ID, count unique usernames
        sharing_df = audit_df.groupby(['check_date', 'device_ids']).agg({
            'username': lambda x: list(x.unique()),
            'assigned_regions': 'first',
            'assigned_areas': 'first',
            'device_models': 'first'
        }).reset_index()

        # Filter for devices used by more than 1 person
        sharing_df['user_count'] = sharing_df['username'].apply(len)
        sharing_df = sharing_df[sharing_df['user_count'] > 1]

        if len(sharing_df) > 0:
            sharing_df['Usernames Involved'] = sharing_df['username'].apply(lambda x: ", ".join(x))
            
            # Display results
            display_sharing = sharing_df[[
                'check_date', 'device_ids', 'device_models', 
                'assigned_regions', 'assigned_areas', 
                'user_count', 'Usernames Involved'
            ]].sort_values(['check_date', 'user_count'], ascending=[False, False])
            
            st.warning(f"🚨 Found {len(display_sharing)} incidents of device sharing.")
            st.dataframe(display_sharing, use_container_width=True)
            
            # Download button
            csv_sharing = display_sharing.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Download Sharing Audit",
                data=csv_sharing,
                file_name=f"device_sharing_audit.csv",
                mime="text/csv"
            )
        else:
            st.success("✅ No same-day device sharing detected for the selected filters.")

# ==============================
# FOOTER
# ==============================
st.markdown("---")
st.caption("📊 Device Compliance Report | Generated with Streamlit")
