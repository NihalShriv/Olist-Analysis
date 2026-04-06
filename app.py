# =========================================
# FILE: app.py
# =========================================

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

st.set_page_config(page_title="Olist Analytics", layout="wide")

# =============================
# LOAD DATA
# =============================
@st.cache_data
def load_data():
    df = pd.read_csv("olist_clean.csv.gz", compression="gzip")
    df["order_purchase_timestamp"] = pd.to_datetime(df["order_purchase_timestamp"])
    df["order_month"] = df["order_purchase_timestamp"].dt.to_period("M").astype(str)
    return df

df = load_data()

# =============================
# KPI CALCULATIONS
# =============================
total_revenue = df["payment_value"].sum()
aov = df["payment_value"].mean()
total_customers = df["customer_unique_id"].nunique()

customer_orders = df.groupby("customer_unique_id")["order_id"].nunique()
churn_rate = (customer_orders == 1).mean()

# =============================
# SIDEBAR
# =============================
st.sidebar.title("Navigation")
tab = st.sidebar.radio("Go to", [
    "Overview", "Retention", "Revenue", "Funnel", "Customers"
])

# =============================
# OVERVIEW
# =============================
if tab == "Overview":

    st.title(" Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Revenue", f"{total_revenue:,.0f}")
    col2.metric("AOV", f"{aov:.2f}")
    col3.metric("Customers", f"{total_customers:,}")
    col4.metric("Churn Rate", f"{churn_rate:.2%}")

    st.subheader("Orders Over Time")
    orders_trend = df.groupby("order_month")["order_id"].count()
    st.line_chart(orders_trend)

# =============================
# RETENTION
# =============================
elif tab == "Retention":

    st.title(" Retention Analysis")

    df["first_purchase_date"] = df.groupby("customer_unique_id")["order_purchase_timestamp"].transform("min")
    df["cohort_month"] = df["first_purchase_date"].dt.to_period("M")

    df["months_since_first"] = (
        (df["order_purchase_timestamp"].dt.year - df["first_purchase_date"].dt.year) * 12 +
        (df["order_purchase_timestamp"].dt.month - df["first_purchase_date"].dt.month)
    )

    cohort = df.groupby(["cohort_month", "months_since_first"])["customer_unique_id"].nunique().reset_index()

    cohort_pivot = cohort.pivot(index="cohort_month", columns="months_since_first", values="customer_unique_id")
    retention = cohort_pivot.divide(cohort_pivot[0], axis=0)

    fig, ax = plt.subplots(figsize=(10, 6))
    sns.heatmap(retention, cmap="Blues", ax=ax)
    st.pyplot(fig)

    st.subheader("Average Retention")
    avg_retention = retention.mean()
    st.line_chart(avg_retention)

# =============================
# REVENUE
# =============================
elif tab == "Revenue":

    st.title(" Revenue Analysis")

    monthly_revenue = df.groupby("order_month")["payment_value"].sum()
    st.line_chart(monthly_revenue)

    st.subheader("Top 10 Customers")
    customer_revenue = df.groupby("customer_unique_id")["payment_value"].sum().sort_values(ascending=False).head(10)
    st.bar_chart(customer_revenue)

    st.subheader("Pareto Curve")
    customer_revenue_all = df.groupby("customer_unique_id")["payment_value"].sum().sort_values(ascending=False)
    cumulative = customer_revenue_all.cumsum() / customer_revenue_all.sum()

    fig, ax = plt.subplots()
    ax.plot(cumulative.values)
    st.pyplot(fig)

# =============================
# FUNNEL
# =============================
elif tab == "Funnel":

    st.title(" Funnel Analysis")

    orders = df["order_id"].nunique()
    payments = df["order_id"].nunique()
    delivered = df["order_id"].nunique()
    reviews = df["review_score"].notnull().sum()

    funnel = pd.DataFrame({
        "stage": ["Orders", "Payments", "Delivered", "Reviews"],
        "users": [orders, payments, delivered, reviews]
    })

    fig, ax = plt.subplots()
    sns.barplot(x="stage", y="users", data=funnel, ax=ax)
    st.pyplot(fig)

# =============================
# RFM
# =============================
elif tab == "Customers":

    st.title("Customer Segmentation (RFM)")

    snapshot_date = df["order_purchase_timestamp"].max() + pd.Timedelta(days=1)

    rfm = df.groupby("customer_unique_id").agg(
        recency=("order_purchase_timestamp", lambda x: (snapshot_date - x.max()).days),
        frequency=("order_id", "nunique"),
        monetary=("payment_value", "sum")
    ).reset_index()

    rfm["r_score"] = pd.qcut(rfm["recency"], 4, labels=[4,3,2,1]).astype(int)
    rfm["f_score"] = pd.qcut(rfm["frequency"].rank(method="first"), 4, labels=[1,2,3,4]).astype(int)
    rfm["m_score"] = pd.qcut(rfm["monetary"], 4, labels=[1,2,3,4]).astype(int)

    rfm["rfm_score"] = rfm["r_score"] + rfm["f_score"] + rfm["m_score"]

    def segment(score):
        if score >= 10:
            return "Champions"
        elif score >= 7:
            return "Loyal"
        elif score >= 5:
            return "At Risk"
        else:
            return "Lost"

    rfm["segment"] = rfm["rfm_score"].apply(segment)

    st.subheader("Segment Distribution")
    st.bar_chart(rfm["segment"].value_counts())

    st.subheader("RFM Scatter")
    fig, ax = plt.subplots()
    sns.scatterplot(x="recency", y="monetary", hue="segment", data=rfm, ax=ax)
    st.pyplot(fig)