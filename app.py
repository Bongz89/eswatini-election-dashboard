import streamlit as st
import pandas as pd

from validation import load_and_validate
from metrics import (
    filter_by_stage,
    compute_candidate_shares,
    compute_constituency_summary,
    compute_regional_summary,
    compute_winners,
)

st.set_page_config(
    page_title="Eswatini Election Reporting Dashboard",
    page_icon="🗳️",
    layout="wide",
)

st.title("Eswatini Election Reporting Dashboard")
st.caption(
    "Non-partisan Tinkhundla system (59 constituencies across 4 regions). "
    "Built with synthetic placeholder data for reporting and validation testing."
)

# --- Sidebar Controls ---
with st.sidebar:
    st.header("1. Data Source")
    uploaded_file = st.file_uploader("Upload results CSV", type=["csv"])
    use_sample = st.checkbox("Use sample dataset", value=(uploaded_file is None))

    st.divider()
    st.header("2. Filters")
    selected_stage = st.radio("Voting Stage", ["Secondary", "Primary"], index=0)

# Resolve input source
if uploaded_file is not None:
    data_source = uploaded_file
    source_label = uploaded_file.name
elif use_sample:
    data_source = "data/sample_results.csv"
    source_label = "data/sample_results.csv (synthetic fixture)"
else:
    st.info("Upload a CSV file in the sidebar or tick **Use sample dataset** to begin.")
    st.stop()

# --- Run Stage 2 Validation ---
clean_df, issues_df, err = load_and_validate(data_source)

if err:
    st.error(f"**Validation Error:** {err}")
    st.stop()

st.success(
    f"Loaded **{source_label}** — **{len(clean_df)}** valid rows | "
    f"**{len(issues_df)}** flagged issues"
)

# --- Filter by Stage & Region ---
stage_df = filter_by_stage(clean_df, selected_stage)
regions = sorted(stage_df["region"].unique().tolist())

with st.sidebar:
    selected_regions = st.multiselect("Regions", options=regions, default=regions)

if not selected_regions:
    st.warning("Select at least one region in the sidebar.")
    st.stop()

filtered_df = stage_df[stage_df["region"].isin(selected_regions)].copy()

# --- Run Stage 3 Metrics ---
const_df = compute_constituency_summary(filtered_df)
reg_df = compute_regional_summary(const_df)
win_df = compute_winners(filtered_df)
shares_df = compute_candidate_shares(filtered_df)

# --- Top KPI Cards ---
total_votes = int(const_df["total_votes"].sum()) if not const_df.empty else 0
total_reg = int(const_df["registered_voters"].sum()) if not const_df.empty else 0
overall_turnout = (total_votes / total_reg * 100) if total_reg > 0 else 0.0
reporting_count = int(const_df["inkhundla"].nunique()) if not const_df.empty else 0

c1, c2, c3, c4 = st.columns(4)
c1.metric("Voting Stage", selected_stage)
c2.metric("Constituencies Reporting", f"{reporting_count}")
c3.metric("Total Valid Votes", f"{total_votes:,}")
c4.metric("Overall Turnout", f"{overall_turnout:.1f}%")

st.divider()

# --- Main Tabs ---
tab_overview, tab_winners, tab_quality = st.tabs(
    ["Overview", "Constituency Winners", f"Data Quality ({len(issues_df)})"]
)

with tab_overview:
    col_left, col_right = st.columns(2)
    with col_left:
        st.subheader("Total Valid Votes by Region")
        if not reg_df.empty:
            st.bar_chart(reg_df.set_index("region")["total_votes"], width="stretch")
    with col_right:
        st.subheader("Voter Turnout (%) by Region")
        if not reg_df.empty:
            st.bar_chart(reg_df.set_index("region")["turnout_pct"], width="stretch")

    st.subheader("Regional Summary")
    st.dataframe(reg_df, width="stretch", hide_index=True)

    st.subheader("Constituency Details")
    st.dataframe(const_df, width="stretch", hide_index=True)

with tab_winners:
    st.subheader(f"Leading Candidates ({selected_stage} Stage)")
    search_term = st.text_input("Filter by constituency (inkhundla) or candidate name", "")
    view_df = win_df.copy()
    if search_term:
        mask = (
            view_df["inkhundla"].str.contains(search_term, case=False, na=False)
            | view_df["winner"].str.contains(search_term, case=False, na=False)
        )
        view_df = view_df[mask]
    st.dataframe(view_df, width="stretch", hide_index=True)

    with st.expander("View All Candidate Vote Shares"):
        st.dataframe(
            shares_df[["region", "inkhundla", "candidate_name", "votes", "vote_share_pct"]],
            width="stretch",
            hide_index=True,
        )

with tab_quality:
    st.subheader("Flagged Data Quality Issues")
    if issues_df.empty:
        st.success("No validation issues found in this dataset.")
    else:
        st.write(
            "These rows were **excluded from KPIs and charts** so that missing, "
            "duplicate, or impossible records do not distort the totals."
        )
        display_cols = [
            "source_row",
            "region",
            "inkhundla",
            "stage",
            "candidate_name",
            "votes_raw",
            "registered_voters",
            "issue_reason",
        ]
        present_cols = [c for c in display_cols if c in issues_df.columns]
        st.dataframe(issues_df[present_cols], width="stretch", hide_index=True)

        csv_bytes = issues_df[present_cols].to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Download Issues Report (CSV)",
            data=csv_bytes,
            file_name="election_data_issues.csv",
            mime="text/csv",
        )
