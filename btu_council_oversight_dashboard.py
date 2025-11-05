import streamlit as st
import pandas as pd
import io
import matplotlib.pyplot as plt

# ------------------------
# PAGE CONFIG
# ------------------------
st.set_page_config(page_title="BTU Council Oversight Dashboard", layout="wide")
st.title("🎓 BTU Council Oversight Dashboard")
st.markdown("Side-by-side view of **what was presented** vs **what should be presented** across "
            "**VC, Finance, Registrar, Committees, and UAPB**.")

# ------------------------
# LOAD DATA
# ------------------------
@st.cache_data
def load_data():
    try:
        return pd.read_csv("btu_council_assessments_extended.csv")
    except:
        # fallback minimal sample
        rows = [
            ("Registrar", "Governance & Secretariat", 
             "Minutes produced but no KPI tracking.", 
             "% of minutes within statutory timelines, % of Council decisions implemented.", 
             "Missing", ""),
            ("University Appointments & Promotions Board (UAPB)", "Recruitment & Staffing", 
             "Recruitments reported narratively, no KPIs.", 
             "% of vacancies filled, average recruitment cycle time.", 
             "Missing", "")
        ]
        return pd.DataFrame(rows, columns=["Report/Entity", "KPI Area / Expectation", 
                                           "What Was Presented", "What Should Be Presented", 
                                           "Status", "Reviewer Notes"])

df = load_data()

# ------------------------
# SIDEBAR FILTERS
# ------------------------
st.sidebar.header("🔍 Filters")
entities = st.sidebar.multiselect("Report / Entity", sorted(df["Report/Entity"].unique()), default=sorted(df["Report/Entity"].unique()))
kpi_areas = st.sidebar.multiselect("KPI Area / Expectation", sorted(df["KPI Area / Expectation"].unique()), default=sorted(df["KPI Area / Expectation"].unique()))
statuses = st.sidebar.multiselect("Review Status", ["Missing", "Partially Addressed", "Addressed"], default=["Missing", "Partially Addressed", "Addressed"])

filtered = df[df["Report/Entity"].isin(entities) & df["KPI Area / Expectation"].isin(kpi_areas) & df["Status"].isin(statuses)]

# ------------------------
# TABS
# ------------------------
tab1, tab2, tab3 = st.tabs(["📊 Oversight Table", "📝 Review & Update", "📈 Summary Charts"])

# ------------------------
# TAB 1: Oversight Table
# ------------------------
with tab1:
    st.subheader("📊 Oversight Table — Presented vs Expected")
    st.dataframe(filtered, use_container_width=True)

    # Export
    buffer = io.BytesIO()
    filtered.to_csv(buffer, index=False)
    st.download_button("⬇️ Download filtered table (CSV)", data=buffer.getvalue(), 
                       file_name="btu_council_oversight_filtered.csv", mime="text/csv")

# ------------------------
# TAB 2: Review & Update
# ------------------------
with tab2:
    st.subheader("📝 Review & Update KPIs")
    left, right = st.columns([1, 2])

    with left:
        pick_entity = st.selectbox("Select Report/Entity", sorted(df["Report/Entity"].unique()))
        kpi_pick = st.selectbox("Select KPI Area", sorted(df[df["Report/Entity"] == pick_entity]["KPI Area / Expectation"].unique()))
        current_row = df[(df["Report/Entity"] == pick_entity) & (df["KPI Area / Expectation"] == kpi_pick)].index[0]

        st.markdown("**What Was Presented**")
        st.write(df.loc[current_row, "What Was Presented"])

        st.markdown("**What Should Be Presented**")
        st.write(df.loc[current_row, "What Should Be Presented"])

        new_status = st.selectbox("Set Status", ["Missing", "Partially Addressed", "Addressed"], 
                                  index=["Missing", "Partially Addressed", "Addressed"].index(df.loc[current_row, "Status"]))
        new_note = st.text_area("Reviewer Notes", df.loc[current_row, "Reviewer Notes"])

        if st.button("✅ Save Update"):
            df.loc[current_row, "Status"] = new_status
            df.loc[current_row, "Reviewer Notes"] = new_note
            df.to_csv("btu_council_assessments_extended.csv", index=False)
            st.success("Saved successfully.")

    with right:
        st.markdown("#### Current KPI Preview")
        preview = df.loc[[current_row]]
        st.dataframe(preview, use_container_width=True)

# ------------------------
# TAB 3: Summary Charts
# ------------------------
with tab3:
    st.subheader("📈 Summary Charts")

    # Counts by status per entity
    chart_df = df.groupby(["Report/Entity", "Status"]).size().unstack(fill_value=0)
    st.write("Counts by status")
    st.dataframe(chart_df, use_container_width=True)

    # Pie chart overall
    overall_counts = df["Status"].value_counts()
    fig1, ax1 = plt.subplots()
    ax1.pie(overall_counts.values, labels=overall_counts.index, autopct='%1.1f%%')
    ax1.set_title("Overall Status Distribution")
    st.pyplot(fig1)

    # Bar chart for Missing
    missing_counts = df[df["Status"] == "Missing"].groupby("Report/Entity").size().sort_values(ascending=False)
    fig2, ax2 = plt.subplots()
    missing_counts.plot(kind="bar", ax=ax2)
    ax2.set_ylabel("Count of Missing")
    ax2.set_title("Missing KPIs by Entity")
    st.pyplot(fig2)

# ------------------------
# Footer
# ------------------------
st.markdown("---")
st.caption("© 2025 Bolgatanga Technical University — Council Oversight Dashboard")
