import streamlit as st
import pandas as pd
import numpy as np

st.set_page_config(page_title="Unauthorized Device Usage Report", layout="wide")

st.title("RA / SUP Unauthorized Device Usage Analysis")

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
        return None

    d = designation.strip().lower()

    for k in SUP_KEYWORDS:
        if k in d:
            return "SUP"

    for k in RA_KEYWORDS:
        if k in d:
            return "RA"

    return None


def is_unauthorized(model):
    return model not in AUTHORIZED_MODELS


@st.cache_data
def prepare_dataframe(df: pd.DataFrame):
    df = df.copy()

    df["role"] = df["designation"].apply(normalize_role)
    df = df[df["role"].isin(["RA", "SUP"])]

    df["unauthorized"] = df["device_models"].apply(is_unauthorized)

    return df


def download_button(df, filename):
    csv = df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Download CSV",
        data=csv,
        file_name=filename,
        mime="text/csv"
    )

# ==============================
# FILE UPLOAD
# ==============================
uploaded_file = st.file_uploader(
    "Upload CSV or Excel file",
    type=["csv", "xlsx", "xls"]
)

if not uploaded_file:
    st.stop()

if uploaded_file.name.endswith(".csv"):
    raw_df = pd.read_csv(uploaded_file)
else:
    raw_df = pd.read_excel(uploaded_file)

df = prepare_dataframe(raw_df)

# ==============================
# VIEW TOGGLE
# ==============================
view_mode = st.radio(
    "View data by:",
    ["Area", "Region"],
    horizontal=True
)

group_col = "assigned_areas" if view_mode == "Area" else "assigned_regions"

# ==============================
# OVERVIEW SECTION
# ==============================
st.subheader("Overview")

total_ra = df[df["role"] == "RA"]["username"].nunique()

ra_sup_unauth_users = (
    df[df["unauthorized"]]
    .groupby(group_col)["username"]
    .nunique()
    .sum()
)

c1, c2 = st.columns(2)

c1.metric("Total RA (Unique Users)", total_ra)
c2.metric("RA + SUP Using Unauthorized Devices", ra_sup_unauth_users)

# ==============================
# TABLE 1
# ==============================
st.subheader(f"{view_mode}-wise RA + SUP Unauthorized Device Summary")

summary = (
    df.groupby(group_col)
    .agg(
        total_ra_sup=("username", "nunique"),
        unauthorized_ra_sup=("unauthorized", lambda x: df.loc[x.index[x], "username"].nunique())
    )
    .reset_index()
)

summary["%"] = (
    (summary["unauthorized_ra_sup"] / summary["total_ra_sup"]) * 100
).round(0).astype(int).astype(str) + "%"

summary = summary.sort_values("unauthorized_ra_sup", ascending=False)

st.dataframe(summary, use_container_width=True)
download_button(summary, f"{view_mode.lower()}_wise_unauthorized_summary.csv")

# ==============================
# TABLE 2
# ==============================
st.subheader(
    f"{view_mode}-wise Count of Unauthorized Device Usage per User"
)

threshold = st.slider(
    "Minimum unauthorized check-ins per user",
    min_value=1,
    max_value=100,
    value=10,
    step=1
)

unauth_users = (
    df[df["unauthorized"]]
    .groupby([group_col, "username"])
    .size()
    .reset_index(name="unauthorized_checkin_count")
)

unauth_users = unauth_users[
    unauth_users["unauthorized_checkin_count"] > threshold
].sort_values("unauthorized_checkin_count", ascending=False)

st.dataframe(unauth_users, use_container_width=True)
download_button(
    unauth_users,
    f"{view_mode.lower()}_wise_high_risk_users_over_{threshold}.csv"
)
