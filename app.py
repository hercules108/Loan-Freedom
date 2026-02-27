import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime, timedelta

# --- PAGE CONFIG ---
st.set_page_config(page_title="Loan Freedom Tracker", layout="wide")

st.title("🚀 Loan Freedom Tracker")
st.markdown("Visualize how early payments crush your mortgage interest.")

# --- SIDEBAR INPUTS ---
with st.sidebar:
    st.header("Loan Details")
    orig_balance = st.number_input("Original Loan Amount ($)", value=736000.0, step=1000.0)
    annual_rate = st.number_input("Interest Rate (%)", value=3.9, step=0.1) / 100
    emi = st.number_input("Monthly EMI ($)", value=3458.29, step=10.0)
    start_date = st.date_input("Start Date", value=datetime(2025, 8, 11))
    
    st.divider()
    st.header("Planned Prepayments")
    # Pre-populating with your existing prepayments
    prepay_data = pd.DataFrame([
        {"Date": datetime(2026, 1, 27), "Amount": 13000.0},
        {"Date": datetime(2026, 2, 19), "Amount": 20000.0},
    ])
    edited_prepay = st.data_editor(prepay_data, num_rows="dynamic")

# --- CALCULATION ENGINE ---
def run_simulation(p, rate, monthly_payment, start, prepays):
    data = []
    curr_bal = p
    curr_date = start
    total_interest = 0
    daily_rate = rate / 365
    
    # Simple dictionary for fast lookup of prepayments
    prepays['Date'] = pd.to_datetime(prepays['Date']).dt.date
    prepay_map = prepays.set_index('Date')['Amount'].to_dict()

    while curr_bal > 0 and len(data) < 15000: # Safety break at ~40 years
        # 1. Calculate Daily Interest
        interest_today = curr_bal * daily_rate
        total_interest += interest_today
        
        # 2. Check for Prepayment
        extra = prepay_map.get(curr_date, 0)
        curr_bal -= extra
        
        # 3. Check for Monthly EMI (on the 11th of every month based on your file)
        if curr_date.day == 11:
            principal_from_emi = monthly_payment - (curr_bal * (rate/12)) # Approx monthly interest
            if principal_from_emi > curr_bal:
                principal_from_emi = curr_bal
            curr_bal -= max(0, principal_from_emi)
        
        data.append({"Date": curr_date, "Balance": max(0, curr_bal), "Interest": total_interest})
        curr_date += timedelta(days=1)
        if curr_bal <= 0: break
            
    return pd.DataFrame(data)

# Run simulations
df_actual = run_simulation(orig_balance, annual_rate, emi, start_date, edited_prepay)
df_baseline = run_simulation(orig_balance, annual_rate, emi, start_date, pd.DataFrame(columns=['Date', 'Amount']))

# --- DASHBOARD METRICS ---
payoff_actual = df_actual['Date'].iloc[-1]
payoff_baseline = df_baseline['Date'].iloc[-1]
months_saved = (payoff_baseline.year - payoff_actual.year) * 12 + (payoff_baseline.month - payoff_actual.month)

col1, col2, col3 = st.columns(3)
col1.metric("New Payoff Date", payoff_actual.strftime('%b %Y'), f"{months_saved} Months Early")
col2.metric("Interest Saved", f"${(df_baseline['Interest'].iloc[-1] - df_actual['Interest'].iloc[-1]):,.2f}", delta_color="normal")
col3.metric("Current Balance", f"${df_actual['Balance'].iloc[-1]:,.2f}")

# --- VISUALIZATION ---
fig = go.Figure()
fig.add_trace(go.Scatter(x=df_baseline['Date'], y=df_baseline['Balance'], name="Original Schedule", line=dict(dash='dash')))
fig.add_trace(go.Scatter(x=df_actual['Date'], y=df_actual['Balance'], name="With Prepayments", fill='tozeroy'))

fig.update_layout(title="Loan Balance Projection", xaxis_title="Year", yaxis_title="Balance ($)", hovermode="x unified")
st.plotly_chart(fig, use_container_width=True)

st.success(f"By making these prepayments, you will be debt-free by **{payoff_actual.strftime('%B %d, %Y')}**!")
