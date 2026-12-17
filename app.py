import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Pharmacovigilance Signal Explorer", page_icon="💊", layout="wide")

@st.cache_data
def load():
    signals = pd.read_csv("signals.csv")
    reports = pd.read_csv("faers_clean.csv", parse_dates=["receive_date"])
    return signals, reports

signals, reports = load()

# Non-specific / noisy terms (हवं तर list वाढव)
GENERIC = {"TOXICITY TO VARIOUS AGENTS", "FALL", "PAIN IN EXTREMITY", "PAIN", "DISCOMFORT",
           "SWELLING", "ILL-DEFINED DISORDER", "DRUG EFFECTIVE FOR UNAPPROVED INDICATION",
           "DEPENDENCE", "OVERDOSE", "INFUSION RELATED REACTION", "EXPOSURE DURING PREGNANCY"}

st.title("💊 Pharmacovigilance Signal Explorer")
st.caption("Source: openFDA FAERS (2023–2025) | Method: PRR & ROR disproportionality analysis")

# ---------- Sidebar ----------
st.sidebar.header("Filters")
drug = st.sidebar.selectbox("Drug", sorted(signals["drug"].unique()))
min_a = st.sidebar.slider("Minimum reports (a)", 3, 500, 30)
min_prr = st.sidebar.slider("Minimum PRR", 1.0, 20.0, 2.0, 0.5)
hide_generic = st.sidebar.checkbox("Hide generic / non-specific terms", value=True)
only_signal = st.sidebar.checkbox("Show only flagged signals", value=True)

d = signals[(signals["drug"] == drug) & (signals["a"] >= min_a) & (signals["PRR"] >= min_prr)]
if hide_generic:
    d = d[~d["reaction"].isin(GENERIC)]
if only_signal:
    d = d[d["signal"]]
d = d.sort_values("PRR", ascending=False)

tab1, tab2, tab3 = st.tabs(["🔎 Signal Explorer", "👥 Report Profile (sample)", "ℹ️ About & Limitations"])

# ---------- Tab 1 ----------
with tab1:
    c1, c2, c3 = st.columns(3)
    c1.metric("Signals shown", len(d))
    c2.metric("Top signal", d.iloc[0]["reaction"].title() if len(d) else "-")
    c3.metric("Highest PRR", f'{d.iloc[0]["PRR"]:.1f}' if len(d) else "-")

    if len(d):
        top = d.head(15).copy()
        top["err_plus"] = top["ROR_high"] - top["ROR"]
        top["err_minus"] = top["ROR"] - top["ROR_low"]
        fig = px.scatter(top, x="ROR", y="reaction", error_x="err_plus", error_x_minus="err_minus",
                         log_x=True, hover_data=["a", "PRR"], title=f"{drug}: ROR with 95% CI (log scale)")
        fig.add_vline(x=1, line_dash="dash", line_color="grey")
        fig.update_layout(yaxis={"categoryorder": "total ascending"}, height=520)
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(d[["reaction", "a", "PRR", "ROR", "ROR_low", "ROR_high"]],
                     use_container_width=True, hide_index=True)
        st.download_button("Download table (CSV)", d.to_csv(index=False), f"{drug}_signals.csv")
    else:
        st.info("या filters साठी signal नाही. Sidebar मधले filters कमी कर.")

# ---------- Tab 2 ----------
with tab2:
    r = reports[reports["drug"] == drug]
    rr = r.drop_duplicates("report_id")
    st.write(f"**{drug}** — sample of {len(rr):,} reports (पूर्ण database नाही)")
    a, b = st.columns(2)
    a.plotly_chart(px.pie(rr, names="serious", title="Serious vs Non-serious"), use_container_width=True)
    b.plotly_chart(px.histogram(rr, x="age_years", nbins=30, title="Age distribution (years)"),
                   use_container_width=True)
    c, e = st.columns(2)
    c.plotly_chart(px.histogram(rr, x="sex", title="Reports by sex"), use_container_width=True)
    topr = r["reaction"].value_counts().head(10).reset_index()
    topr.columns = ["reaction", "count"]
    e.plotly_chart(px.bar(topr.sort_values("count"), x="count", y="reaction", orientation="h",
                          title="Top 10 reactions (sample)"), use_container_width=True)

# ---------- Tab 3 ----------
with tab3:
    st.markdown("""
**Method:** openFDA FAERS data (2023–2025). PRR and ROR are calculated from the 2×2 contingency table.
A signal is flagged when reports ≥ 3, PRR ≥ 2 and the lower 95% CI of ROR > 1.

**Limitations**
- A signal shows a *statistical association*, **not proof of causation**.
- FAERS is a voluntary reporting system: under-reporting, duplicate reports and reporting bias exist.
- Drug matching uses `generic_name`, so combination products can be included.
- Report Profile tab uses a *sample*, not the full database.
- This tool is for learning/portfolio purposes, not for medical decisions.
""")