
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from dataclasses import dataclass
from typing import List, Dict, Optional

st.set_page_config(page_title="BTU Governing Council Dashboard", layout="wide")

# -------------------------
# ---- Data Structures ----
# -------------------------
@dataclass
class KPI:
    pillar: str
    kpi: str
    value: float
    target: Optional[float]
    year: int
    quarter: int
    school: Optional[str] = None
    gender: Optional[str] = None
    district: Optional[str] = None
    program: Optional[str] = None

# -------------------------
# ---- Helper Functions ----
# -------------------------

def generate_dummy_kpi_data(years: List[int]) -> pd.DataFrame:
    np.random.seed(42)
    pillars = [
        "Academic Excellence & Student Success",
        "Faculty Development & Research",
        "Innovation, Entrepreneurship & Skills",
        "Access, Inclusion & Digital Reach",
        "Infrastructure & Green Innovation",
        "Governance & Stakeholder Trust",
        "Finance, Resource Mobilization & Sustainability",
    ]
    kpis_by_pillar: Dict[str, List[str]] = {
        pillars[0]: ["Enrollment Growth Rate (%)", "Graduation Rate (%)", "Employability 12m (%)", "Student-to-Faculty Ratio", "Student Satisfaction (0-100)"],
        pillars[1]: ["% Faculty w/ Terminal Degree", "Publications (count)", "External Research Grants (USD)", "Faculty Dev. Hours"],
        pillars[2]: ["Startups Incubated (count)", "TVET/Coding Certs Awarded", "Community Projects Implemented", "Hackathon Participation (count)"],
        pillars[3]: ["Female Enrollment (%)", "Students from Deprived Districts (count)", "Rural Learning Hubs Operational", "Digital Device Access (%)"],
        pillars[4]: ["Smart Campus Coverage (%)", "Renewable Energy Share (%)", "Facility Utilization Rate (%)"],
        pillars[5]: ["Conflict Resolution Index (0-100)", "Council Decision Implementation (%)", "Alumni Engagement Score (0-100)", "Transparency Scorecard (0-100)"],
        pillars[6]: ["IGF Growth (%)", "Grant Funding Secured (USD)", "Cost per Graduate (USD)", "% Budget on Strategic Priorities"],
    }

    rows = []
    schools = ["Engineering", "Agriculture", "Built Environment", "Applied Science & Arts", "Business & Management"]
    districts = ["Bongo", "Bawku East", "Bawku West", "Binduri", "Garu", "Sandema", "Navrongo", "Tongo", "Nabdam"]

    for year in years:
        for q in [1, 2, 3, 4]:
            for pillar, kpis in kpis_by_pillar.items():
                for k in kpis:
                    base = np.random.uniform(40, 90)
                    value = base + np.random.normal(0, 5)
                    target = base + np.random.uniform(2, 10)
                    rows.append({
                        'pillar': pillar,
                        'kpi': k,
                        'value': round(value, 2),
                        'target': round(target, 2),
                        'year': year,
                        'quarter': q,
                        'school': np.random.choice(schools),
                        'gender': np.random.choice(['Male','Female']),
                        'district': np.random.choice(districts),
                        'program': np.random.choice(['BTech','HND','Diploma'])
                    })
    return pd.DataFrame(rows)


def load_user_data() -> Optional[pd.DataFrame]:
    uploaded = st.sidebar.file_uploader("Upload unified KPI CSV (optional)", type=["csv"]) 
    if uploaded is not None:
        df = pd.read_csv(uploaded)
        expected_cols = {'pillar','kpi','value','target','year','quarter'}
        missing = expected_cols - set(df.columns)
        if missing:
            st.sidebar.error(f"Uploaded file missing columns: {missing}")
            return None
        return df
    return None


def kpi_card(label: str, value: float, delta: Optional[float] = None, help_text: Optional[str] = None):
    col = st.container()
    with col:
        st.metric(label=label, value=f"{value:,.2f}" if isinstance(value, (int,float)) else value,
                  delta=f"{delta:+.2f}" if delta is not None else None, help=help_text)


def kpi_grid(df: pd.DataFrame, pillar: str, year: int, quarter: Optional[int] = None):
    subset = df[(df['pillar'] == pillar) & (df['year'] == year)]
    if quarter:
        subset = subset[subset['quarter'] == quarter]
    # Aggregate (mean) where multiple schools/districts exist
    agg = subset.groupby(['kpi','year','quarter'], as_index=False).agg({'value':'mean','target':'mean'})
    cols = st.columns(4)
    for i, (_, row) in enumerate(agg.iterrows()):
        with cols[i % 4]:
            kpi_card(row['kpi'], row['value'], (row['value']-row['target']))


def kpi_gap_table(df: pd.DataFrame, pillar: str, year: int):
    subset = df[(df['pillar'] == pillar) & (df['year'] == year)]
    agg = subset.groupby(['kpi'], as_index=False).agg({'value':'mean','target':'mean'})
    agg['gap'] = agg['value'] - agg['target']
    agg = agg.sort_values('gap')
    st.dataframe(agg, use_container_width=True)


def time_trend(df: pd.DataFrame, pillar: str, kpi: str):
    sub = df[(df['pillar']==pillar) & (df['kpi']==kpi)].groupby(['year','quarter'], as_index=False)['value'].mean()
    fig = px.line(sub, x='year', y='value', color='quarter', markers=True,
                  title=f"{kpi} – Trend")
    st.plotly_chart(fig, use_container_width=True)


def council_scorecard(df: pd.DataFrame, year: int):
    st.subheader("Council Scorecard – Progress vs Targets")
    agg = df[df['year']==year].groupby(['pillar','kpi'], as_index=False).agg({'value':'mean','target':'mean'})
    agg['% Achieved'] = 100*agg['value']/agg['target']
    agg['Status'] = pd.cut(agg['% Achieved'], bins=[0,80,95,200], labels=['Off-track','On-watch','On-track'])
    st.dataframe(agg.sort_values(['pillar','% Achieved'], ascending=[True, False]), use_container_width=True)

    status_counts = agg.groupby(['pillar','Status']).size().reset_index(name='count')
    fig = px.bar(status_counts, x='pillar', y='count', color='Status', barmode='group',
                 title='KPI Status by Pillar')
    st.plotly_chart(fig, use_container_width=True)


def filter_dataframe(df: pd.DataFrame):
    sidebar = st.sidebar
    years = sorted(df['year'].unique())
    year = sidebar.selectbox('Year', years, index=len(years)-1)
    quarters = ['All'] + sorted(df[df['year']==year]['quarter'].unique().tolist())
    quarter = sidebar.selectbox('Quarter', quarters, index=0)

    schools = ['All'] + sorted(df['school'].dropna().unique().tolist())
    school = sidebar.selectbox('School', schools, index=0)

    pillar_list = ['All'] + sorted(df['pillar'].unique().tolist())
    pillar = sidebar.selectbox('Pillar', pillar_list, index=0)

    if quarter != 'All':
        df = df[df['quarter']==quarter]
    if school != 'All':
        df = df[df['school']==school]
    if pillar != 'All':
        df = df[df['pillar']==pillar]
    df = df[df['year']==year]

    return df, year, None if quarter=='All' else quarter, None if pillar=='All' else pillar


# -------------------------
# ---- Main App -----------
# -------------------------

def main():
    st.title("Bolgatanga Technical University – Governing Council KPI Dashboard")
    st.caption("Monitoring transformation, performance, inclusion, and governance integrity.")

    # Data load or dummy
    user_df = load_user_data()
    if user_df is None:
        st.info("No KPI file uploaded. Using dummy data for demonstration.")
        df = generate_dummy_kpi_data(list(range(2022, 2026)))
    else:
        df = user_df

    # Filters
    filt_df, year, quarter, selected_pillar = filter_dataframe(df)

    # Navigation
    tabs = st.tabs([
        "Council Scorecard",
        "Academic Excellence",
        "Faculty & Research",
        "Innovation & Entrepreneurship",
        "Access & Inclusion",
        "Infrastructure & Green",
        "Governance & Trust",
        "Finance & Sustainability",
    ])

    # 1. Council Scorecard
    with tabs[0]:
        council_scorecard(filt_df, year)

    # Map tab index to pillar name
    pillar_map = {
        1: "Academic Excellence & Student Success",
        2: "Faculty Development & Research",
        3: "Innovation, Entrepreneurship & Skills",
        4: "Access, Inclusion & Digital Reach",
        5: "Infrastructure & Green Innovation",
        6: "Governance & Stakeholder Trust",
        7: "Finance, Resource Mobilization & Sustainability",
    }

    # Build per-pillar views
    for idx in range(1, 8):
        with tabs[idx]:
            pillar_name = pillar_map[idx]
            st.subheader(pillar_name)
            kpi_grid(filt_df, pillar_name, year, quarter)
            with st.expander("KPI Gap Table (Value vs Target)"):
                kpi_gap_table(filt_df, pillar_name, year)

            # Choose one KPI to trend
            kpi_choices = filt_df[filt_df['pillar']==pillar_name]['kpi'].unique().tolist()
            if kpi_choices:
                chosen = st.selectbox("Select KPI to view time trend", kpi_choices, key=f"trend_{idx}")
                time_trend(df, pillar_name, chosen)
            else:
                st.info("No KPI data for this pillar with current filters.")

    # Download filtered data
    st.sidebar.download_button(
        label="Download filtered KPI data (CSV)",
        data=filt_df.to_csv(index=False).encode('utf-8'),
        file_name=f"btu_kpi_filtered_{year}.csv",
        mime="text/csv",
    )

    st.sidebar.markdown("---")
    st.sidebar.caption("Built for BTU Governing Council – draft interface. Configure with your live datasets.")


if __name__ == "__main__":
    main()
