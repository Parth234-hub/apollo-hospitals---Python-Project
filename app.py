import streamlit as st
import pandas as pd
import plotly.express as px

# --- Page Config ---
st.set_page_config(
    page_title="Apollo Healthcare Analytics Dashboard",
    page_icon="🏥",
    layout="wide"
)

# --- Load & Cache Data ---
@st.cache_data
def load_data():
    fact = pd.read_csv("apollo_appointments_fact.csv")
    doctors = pd.read_csv("apollo_doctors_dim.csv")
    
    # Convert date column
    fact["appointment_date"] = pd.to_datetime(fact["appointment_date"])
    fact["year_month"] = fact["appointment_date"].dt.to_period("M").astype(str)
    
    # Fill NaNs for cleaner charts
    fact["patient_chronic_condition"] = fact["patient_chronic_condition"].fillna("None")
    fact["cancellation_reason"] = fact["cancellation_reason"].fillna("Not Cancelled")
    fact["insurance_provider"] = fact["insurance_provider"].fillna("Uninsured")
    fact["membership_type"] = fact["membership_type"].fillna("Non-Member")
    
    # Merge doctor details into fact table
    merged = fact.merge(
        doctors[["doctor_id", "doctor_name", "qualification", "experience_years", "rating", "total_reviews", "teleconsult_enabled"]],
        on="doctor_id",
        how="left"
    )
    return merged, doctors

df, doctors_df = load_data()

# --- Sidebar Filters ---
st.sidebar.title("🔍 Dashboard Filters")

years = sorted(df["appointment_year"].dropna().unique())
selected_years = st.sidebar.multiselect("Select Year", years, default=years)

cities = sorted(df["city"].dropna().unique())
selected_cities = st.sidebar.multiselect("Select City", cities, default=cities)

specialties = sorted(df["specialty"].dropna().unique())
selected_specialties = st.sidebar.multiselect("Select Specialty", specialties, default=specialties)

appt_types = sorted(df["appointment_type"].dropna().unique())
selected_types = st.sidebar.multiselect("Appointment Type", appt_types, default=appt_types)

# Apply Filters
filtered_df = df[
    (df["appointment_year"].isin(selected_years)) &
    (df["city"].isin(selected_cities)) &
    (df["specialty"].isin(selected_specialties)) &
    (df["appointment_type"].isin(selected_types))
]

completed_df = filtered_df[filtered_df["appointment_status"] == "Completed"]

# --- Title ---
st.title("🏥 Apollo Hospitals — Appointments & Operations Dashboard")
st.markdown("Interactive project dashboard analyzing **75,000 appointments** across **320 doctors**.")

if filtered_df.empty:
    st.warning("No data matches your current filter selection. Please adjust the sidebar filters.")
    st.stop()

# --- Top KPI Cards ---
total_appts = len(filtered_df)
completion_rate = (len(completed_df) / total_appts) * 100
no_show_rate = (filtered_df["appointment_status"] == "No-Show").mean() * 100
total_revenue = filtered_df["revenue_realized"].sum()
avg_satisfaction = completed_df["patient_satisfaction_score"].mean()
avg_wait = completed_df["wait_time_minutes"].mean()

c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Total Appointments", f"{total_appts:,}")
c2.metric("Completion Rate", f"{completion_rate:.1f}%")
c3.metric("No-Show Rate", f"{no_show_rate:.1f}%")
c4.metric("Total Revenue", f"₹{total_revenue/1e6:.2f}M")
c5.metric("Avg Satisfaction", f"{avg_satisfaction:.2f} / 5")
c6.metric("Avg Wait Time", f"{avg_wait:.1f} min")

st.divider()

# --- Navigation Tabs ---
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📈 Overview & Trends",
    "💰 Revenue & Insurance",
    "⏱️ No-Show & Operations",
    "👨‍⚕️ Doctor Performance",
    "👥 Patients & Raw Data"
])

# ================= TAB 1: OVERVIEW & TRENDS =================
with tab1:
    col1, col2 = st.columns([2, 1])
    
    with col1:
        monthly = filtered_df.groupby("year_month").size().reset_index(name="Appointments")
        fig_trend = px.line(
            monthly, x="year_month", y="Appointments", markers=True,
            title="Monthly Appointment Volume Trend"
        )
        fig_trend.update_layout(xaxis_title="Month", yaxis_title="Appointments")
        st.plotly_chart(fig_trend, use_container_width=True)
        
    with col2:
        status_counts = filtered_df["appointment_status"].value_counts().reset_index()
        status_counts.columns = ["Status", "Count"]
        fig_status = px.pie(
            status_counts, names="Status", values="Count", hole=0.45,
            title="Appointment Status Breakdown"
        )
        st.plotly_chart(fig_status, use_container_width=True)

    col3, col4 = st.columns(2)
    with col3:
        channel_counts = filtered_df["booking_channel"].value_counts().reset_index()
        channel_counts.columns = ["Channel", "Count"]
        fig_channel = px.bar(
            channel_counts, x="Channel", y="Count", color="Channel",
            title="Appointments by Booking Channel"
        )
        st.plotly_chart(fig_channel, use_container_width=True)

    with col4:
        type_counts = filtered_df["appointment_type"].value_counts().reset_index()
        type_counts.columns = ["Type", "Count"]
        fig_type = px.bar(
            type_counts, x="Type", y="Count", color="Type",
            title="Appointments by Consultation Mode"
        )
        st.plotly_chart(fig_type, use_container_width=True)

# ================= TAB 2: REVENUE & INSURANCE =================
with tab2:
    col1, col2 = st.columns(2)
    
    with col1:
        rev_spec = completed_df.groupby("specialty")["revenue_realized"].sum().sort_values(ascending=True).reset_index()
        fig_rev_spec = px.bar(
            rev_spec, x="revenue_realized", y="specialty", orientation="h",
            title="Revenue Realized by Specialty (₹)"
        )
        st.plotly_chart(fig_rev_spec, use_container_width=True)
        
    with col2:
        rev_city = completed_df.groupby("city")["revenue_realized"].sum().sort_values(ascending=False).reset_index()
        fig_rev_city = px.bar(
            rev_city, x="city", y="revenue_realized", color="city",
            title="Revenue Realized by City (₹)"
        )
        st.plotly_chart(fig_rev_city, use_container_width=True)

    col3, col4 = st.columns(2)
    with col3:
        ins_split = pd.DataFrame({
            "Source": ["Insurance Covered", "Patient Out-of-Pocket"],
            "Amount": [completed_df["insurance_covered_amount"].sum(), completed_df["patient_out_of_pocket"].sum()]
        })
        fig_ins = px.pie(ins_split, names="Source", values="Amount", hole=0.4, title="Insurance vs. Out-of-Pocket Revenue")
        st.plotly_chart(fig_ins, use_container_width=True)

    with col4:
        pay_mode = completed_df["payment_mode"].value_counts().reset_index()
        pay_mode.columns = ["Payment Mode", "Count"]
        fig_pay = px.bar(pay_mode, x="Payment Mode", y="Count", color="Payment Mode", title="Payment Modes (Completed Visits)")
        st.plotly_chart(fig_pay, use_container_width=True)

# ================= TAB 3: NO-SHOW & OPERATIONS =================
with tab3:
    col1, col2 = st.columns(2)
    
    with col1:
        rem_noshow = filtered_df.groupby("reminders_sent").apply(
            lambda x: (x["appointment_status"] == "No-Show").mean() * 100
        ).reset_index(name="No-Show Rate (%)")
        fig_rem = px.bar(
            rem_noshow, x="reminders_sent", y="No-Show Rate (%)",
            title="Impact of Reminders Sent on No-Show Rate (%)",
            text_auto=".1f"
        )
        st.plotly_chart(fig_rem, use_container_width=True)
        
    with col2:
        cancel_df = filtered_df[filtered_df["appointment_status"] == "Cancelled"]
        cancel_reasons = cancel_df["cancellation_reason"].value_counts().reset_index()
        cancel_reasons.columns = ["Reason", "Count"]
        fig_cancel = px.bar(
            cancel_reasons, x="Count", y="Reason", orientation="h",
            title="Top Cancellation Reasons"
        )
        st.plotly_chart(fig_cancel, use_container_width=True)

    col3, col4 = st.columns(2)
    with col3:
        hour_counts = filtered_df.groupby("appointment_hour").size().reset_index(name="Appointments")
        fig_hour = px.bar(
            hour_counts, x="appointment_hour", y="Appointments",
            title="Peak Appointment Hours (24-Hour Format)"
        )
        st.plotly_chart(fig_hour, use_container_width=True)

    with col4:
        tod_wait = completed_df.groupby("time_of_day")[["wait_time_minutes", "consultation_duration_min"]].mean().reset_index()
        fig_wait = px.bar(
            tod_wait, x="time_of_day", y=["wait_time_minutes", "consultation_duration_min"],
            barmode="group", title="Avg Wait Time vs. Consultation Duration by Time of Day"
        )
        st.plotly_chart(fig_wait, use_container_width=True)

# ================= TAB 4: DOCTOR PERFORMANCE =================
with tab4:
    doc_perf = completed_df.groupby(["doctor_id", "doctor_name", "specialty", "city"]).agg(
        Completed_Appts=("appointment_id", "count"),
        Total_Revenue=("revenue_realized", "sum"),
        Avg_Satisfaction=("patient_satisfaction_score", "mean"),
        Avg_Utilization=("doctor_utilization_pct", "mean")
    ).reset_index().sort_values("Total_Revenue", ascending=False)

    col1, col2 = st.columns(2)
    with col1:
        top_10_docs = doc_perf.head(10)
        fig_top_doc = px.bar(
            top_10_docs, x="Total_Revenue", y="doctor_name", orientation="h",
            color="specialty", title="Top 10 Doctors by Revenue Realized (₹)"
        )
        fig_top_doc.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_top_doc, use_container_width=True)

    with col2:
        fig_doc_scatter = px.scatter(
            doctors_df, x="experience_years", y="rating", size="total_reviews",
            color="specialty", hover_name="doctor_name",
            title="Doctor Experience vs. Platform Rating (All 320 Doctors)"
        )
        st.plotly_chart(fig_doc_scatter, use_container_width=True)

    st.subheader("📋 Doctor Performance Table")
    st.dataframe(doc_perf, use_container_width=True)

# ================= TAB 5: PATIENTS & RAW DATA =================
with tab5:
    col1, col2 = st.columns(2)
    
    with col1:
        age_gender = filtered_df.groupby(["age_group", "patient_gender"]).size().reset_index(name="Count")
        fig_age = px.bar(
            age_gender, x="age_group", y="Count", color="patient_gender", barmode="group",
            title="Patient Distribution by Age Group & Gender"
        )
        st.plotly_chart(fig_age, use_container_width=True)
        
    with col2:
        chronic = filtered_df[filtered_df["patient_chronic_condition"] != "None"]["patient_chronic_condition"].value_counts().reset_index()
        chronic.columns = ["Condition", "Count"]
        fig_chronic = px.bar(
            chronic, x="Count", y="Condition", orientation="h",
            title="Appointments by Chronic Condition"
        )
        st.plotly_chart(fig_chronic, use_container_width=True)

    st.subheader("🗂️ Filtered Raw Data Explorer (First 500 Rows)")
    st.dataframe(filtered_df.head(500), use_container_width=True)

    csv_data = filtered_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⬇️ Download Filtered Data as CSV",
        data=csv_data,
        file_name="apollo_filtered_appointments.csv",
        mime="text/csv"
    )