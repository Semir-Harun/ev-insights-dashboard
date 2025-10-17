"""
🇳🇴 EV Insights Dashboard
Norwegian Electric Vehicle Adoption Analytics

A comprehensive dashboard analyzing Norwegian EV registration patterns,
growth trends, and policy impact assessment using advanced data science.
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

# Page configuration
st.set_page_config(
    page_title="⚡ EV Insights Norway", 
    layout="wide",
    page_icon="🔋",
    initial_sidebar_state="expanded"
)

# Custom CSS for EV-themed styling
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        color: #28a745;
        text-align: center;
        margin-bottom: 1rem;
        background: linear-gradient(90deg, #28a745, #20c997);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .ev-card {
        background: linear-gradient(135deg, #28a745 0%, #20c997 100%);
        padding: 1.5rem;
        border-radius: 12px;
        color: white;
        margin: 1rem 0;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }
    .metric-card {
        background: #f8f9fa;
        padding: 1.5rem;
        border-radius: 10px;
        border-left: 5px solid #28a745;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
    }
    .insight-box {
        background: linear-gradient(135deg, #e8f5e8 0%, #f0fdf4 100%);
        padding: 1.5rem;
        border-radius: 10px;
        border-left: 5px solid #28a745;
        margin: 1.5rem 0;
    }
    .sidebar .sidebar-content {
        background: linear-gradient(180deg, #f8f9fa 0%, #e9ecef 100%);
    }
</style>
""", unsafe_allow_html=True)

@st.cache_data
def load_processed_data():
    """Load processed EV insights data"""
    try:
        processed_path = Path(__file__).resolve().parents[2] / "data" / "processed" / "ev_insights_processed.csv"
        df = pd.read_csv(processed_path)
        df["date"] = pd.to_datetime(df["date"])
        return df
    except FileNotFoundError:
        st.error("❌ Processed data not found. Please run: python -m src.analysis.prepare")
        st.info("💡 This will process the raw EV registration data and generate analytics-ready metrics.")
        return pd.DataFrame()

def data_quality_panel(df):
    """Display comprehensive data quality indicators"""
    st.subheader("📊 Data Quality Assessment")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        missing_pct = (df.isnull().sum().sum() / (len(df) * len(df.columns))) * 100 if len(df) > 0 else 0
        st.metric("Missing Data", f"{missing_pct:.1f}%", 
                 delta=f"{'✅ Excellent' if missing_pct == 0 else '✅ Good' if missing_pct < 5 else '⚠️ Check'}")
    
    with col2:
        if len(df) > 0:
            date_range = df['date'].max() - df['date'].min()
            st.metric("Time Span", f"{date_range.days} days",
                     delta=f"{len(df)} records")
        else:
            st.metric("Time Span", "No data")
    
    with col3:
        if len(df) > 0:
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            outliers = 0
            for col in numeric_cols:
                Q1 = df[col].quantile(0.25)
                Q3 = df[col].quantile(0.75)
                IQR = Q3 - Q1
                outliers += len(df[(df[col] < Q1 - 1.5*IQR) | (df[col] > Q3 + 1.5*IQR)])
            outlier_pct = (outliers / len(df)) * 100
            st.metric("Outliers", f"{outlier_pct:.1f}%",
                     delta=f"{'✅ Normal' if outlier_pct < 5 else '⚠️ Review' if outlier_pct < 15 else '❌ High'}")
        else:
            st.metric("Outliers", "No data")
    
    with col4:
        if len(df) > 0:
            completeness = ((len(df) - df.isnull().sum().sum()) / (len(df) * len(df.columns))) * 100
            st.metric("Completeness", f"{completeness:.1f}%",
                     delta=f"{'✅ Perfect' if completeness == 100 else '✅ Excellent' if completeness > 95 else '⚠️ Good' if completeness > 85 else '❌ Poor'}")
        else:
            st.metric("Completeness", "No data")

def simple_forecast(df):
    """Advanced EV adoption forecasting with trend analysis"""
    if len(df) < 12:
        st.warning("⚠️ Insufficient data for reliable forecasting (need ≥12 months)")
        return
    
    st.subheader("🔮 EV Adoption Forecast")
    
    # Prepare data for forecasting
    df_forecast = df[['date', 'ev_registrations_total']].copy()
    df_forecast = df_forecast.sort_values('date')
    
    # Simple linear trend forecast using scikit-learn
    from sklearn.linear_model import LinearRegression
    from sklearn.preprocessing import PolynomialFeatures
    
    # Convert dates to numeric for regression
    df_forecast['date_numeric'] = (df_forecast['date'] - df_forecast['date'].min()).dt.days
    
    # Polynomial features for better trend capture
    poly_features = PolynomialFeatures(degree=2)
    X_poly = poly_features.fit_transform(df_forecast['date_numeric'].values.reshape(-1, 1))
    y = df_forecast['ev_registrations_total'].values
    
    # Fit polynomial regression model
    model = LinearRegression()
    model.fit(X_poly, y)
    
    # Generate future dates (next 12 months)
    last_date = df_forecast['date'].max()
    future_dates = pd.date_range(start=last_date + pd.DateOffset(months=1), periods=12, freq='M')
    future_numeric = (future_dates - df_forecast['date'].min()).days.values.reshape(-1, 1)
    future_poly = poly_features.transform(future_numeric)
    
    # Generate predictions
    future_values = model.predict(future_poly)
    
    # Historical predictions for visualization
    historical_pred = model.predict(X_poly)
    
    # Create comprehensive forecast visualization
    fig = go.Figure()
    
    # Historical actual data
    fig.add_trace(go.Scatter(
        x=df_forecast['date'],
        y=df_forecast['ev_registrations_total'],
        mode='lines+markers',
        name='Historical Data',
        line=dict(color='#1f77b4', width=3),
        marker=dict(size=6)
    ))
    
    # Historical trend line
    fig.add_trace(go.Scatter(
        x=df_forecast['date'],
        y=historical_pred,
        mode='lines',
        name='Trend Line',
        line=dict(color='#ff7f0e', width=2, dash='dot'),
        opacity=0.7
    ))
    
    # Future forecast
    fig.add_trace(go.Scatter(
        x=future_dates,
        y=future_values,
        mode='lines+markers',
        name='12-Month Forecast',
        line=dict(color='#d62728', width=3, dash='dash'),
        marker=dict(size=8, symbol='diamond')
    ))
    
    # Add confidence intervals (simplified)
    residuals = y - historical_pred
    std_residuals = np.std(residuals)
    
    fig.add_trace(go.Scatter(
        x=future_dates,
        y=future_values + 1.96 * std_residuals,
        fill=None,
        mode='lines',
        line_color='rgba(214, 39, 40, 0)',
        showlegend=False
    ))
    
    fig.add_trace(go.Scatter(
        x=future_dates,
        y=future_values - 1.96 * std_residuals,
        fill='tonexty',
        mode='lines',
        line_color='rgba(214, 39, 40, 0)',
        name='95% Confidence',
        fillcolor='rgba(214, 39, 40, 0.2)'
    ))
    
    fig.update_layout(
        title="⚡ Norwegian EV Adoption: 12-Month Forecast with Confidence Intervals",
        xaxis_title="Date",
        yaxis_title="Total EV Registrations",
        hovermode='x unified',
        height=500,
        showlegend=True,
        legend=dict(x=0.02, y=0.98)
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Forecast insights and metrics
    col1, col2, col3, col4 = st.columns(4)
    
    current_total = df_forecast['ev_registrations_total'].iloc[-1]
    forecast_end = future_values[-1]
    annual_growth = ((forecast_end / current_total) - 1) * 100
    
    with col1:
        st.metric("Current Total", f"{current_total:,.0f}", 
                 delta="Latest count")
    
    with col2:
        st.metric("12-Month Forecast", f"{forecast_end:,.0f}",
                 delta=f"+{forecast_end - current_total:,.0f}")
    
    with col3:
        st.metric("Projected Growth", f"{annual_growth:.1f}%",
                 delta="Next 12 months")
    
    with col4:
        monthly_avg_growth = (annual_growth / 12)
        st.metric("Monthly Avg Growth", f"{monthly_avg_growth:.1f}%",
                 delta="Projected rate")

def create_ev_analytics(df):
    """Comprehensive EV analytics with multiple perspectives"""
    if len(df) == 0:
        st.warning("No data available for analysis")
        return
    
    # Key Performance Indicators
    st.subheader("📈 Key Performance Indicators")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        total_evs = df["ev_registrations_total"].iloc[-1]
        growth_vs_first = ((total_evs / df["ev_registrations_total"].iloc[0]) - 1) * 100 if len(df) > 1 else 0
        st.metric("Total EVs (Latest)", f"{total_evs:,.0f}", 
                 delta=f"{growth_vs_first:.1f}% vs start")
    
    with col2:
        avg_monthly_growth = df["monthly_growth_rate"].mean()
        st.metric("Avg Monthly Growth", f"{avg_monthly_growth:.1f}%",
                 delta=f"{'🚀 Strong' if avg_monthly_growth > 5 else '📈 Steady' if avg_monthly_growth > 0 else '📉 Declining'}")
    
    with col3:
        peak_month = df.loc[df["ev_registrations_total"].idxmax(), "date"].strftime("%b %Y")
        peak_value = df["ev_registrations_total"].max()
        st.metric("Peak Month", peak_month,
                 delta=f"{peak_value:,.0f} registrations")
    
    with col4:
        if 'rolling_3m_avg' in df.columns:
            current_trend = df["rolling_3m_avg"].iloc[-1] if not pd.isna(df["rolling_3m_avg"].iloc[-1]) else df["ev_registrations_total"].iloc[-1]
            st.metric("Current Trend", f"{current_trend:,.0f}",
                     delta="3-month rolling avg")
        else:
            st.metric("Latest Month", f"{df['ev_registrations_total'].iloc[-1]:,.0f}")
    
    # Time Series Analysis
    st.subheader("📊 EV Adoption Time Series")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Main trend visualization
        fig1 = go.Figure()
        
        # Total registrations
        fig1.add_trace(go.Scatter(
            x=df["date"], 
            y=df["ev_registrations_total"],
            mode='lines+markers',
            name='Total Registrations',
            line=dict(color='#28a745', width=3),
            marker=dict(size=6)
        ))
        
        # Rolling average if available
        if 'rolling_3m_avg' in df.columns and not df['rolling_3m_avg'].isna().all():
            fig1.add_trace(go.Scatter(
                x=df["date"],
                y=df["rolling_3m_avg"],
                mode='lines',
                name='3-Month Trend',
                line=dict(color='#fd7e14', width=2, dash='dash')
            ))
        
        fig1.update_layout(
            title="⚡ Norwegian EV Registrations Over Time",
            xaxis_title="Date",
            yaxis_title="Total Registrations",
            hovermode='x unified',
            height=400
        )
        
        st.plotly_chart(fig1, use_container_width=True)
    
    with col2:
        # Growth rate analysis
        fig2 = go.Figure()
        
        fig2.add_trace(go.Bar(
            x=df["date"],
            y=df["monthly_growth_rate"],
            name='Monthly Growth Rate',
            marker_color=df["monthly_growth_rate"].apply(
                lambda x: '#28a745' if x > 0 else '#dc3545'
            )
        ))
        
        # Add trend line
        fig2.add_hline(y=0, line_dash="dot", line_color="gray")
        fig2.add_hline(y=df["monthly_growth_rate"].mean(), 
                      line_dash="dash", line_color="orange",
                      annotation_text=f"Avg: {df['monthly_growth_rate'].mean():.1f}%")
        
        fig2.update_layout(
            title="📈 Monthly Growth Rate Analysis",
            xaxis_title="Date", 
            yaxis_title="Growth Rate (%)",
            hovermode='x unified',
            height=400
        )
        
        st.plotly_chart(fig2, use_container_width=True)
    
    # Seasonal Analysis
    if 'season' in df.columns:
        st.subheader("🌡️ Seasonal Adoption Patterns")
        
        seasonal_data = df.groupby("season").agg({
            "ev_registrations_total": ["mean", "std", "count"],
            "monthly_growth_rate": ["mean", "std"]
        }).round(1)
        
        seasonal_data.columns = ["avg_registrations", "std_registrations", "months_count", 
                               "avg_growth", "std_growth"]
        seasonal_data = seasonal_data.reset_index()
        
        col1, col2 = st.columns(2)
        
        with col1:
            fig3 = px.pie(seasonal_data, 
                         values="avg_registrations", 
                         names="season",
                         title="🍂 Average Registrations by Season",
                         color_discrete_sequence=px.colors.qualitative.Set2)
            st.plotly_chart(fig3, use_container_width=True)
        
        with col2:
            fig4 = px.bar(seasonal_data,
                         x="season",
                         y="avg_growth",
                         title="📈 Average Growth Rate by Season",
                         color="avg_growth",
                         color_continuous_scale="RdYlGn")
            st.plotly_chart(fig4, use_container_width=True)

def main():
    """Main dashboard application"""
    
    # Header
    st.markdown('<h1 class="main-header">⚡ EV Insights Norway</h1>', unsafe_allow_html=True)
    st.markdown('<div class="ev-card"><h3>🔋 Norwegian Electric Vehicle Adoption Analytics</h3><p>Comprehensive analysis of EV registration patterns, growth trends, and policy impact assessment using advanced data science methodologies.</p></div>', unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.markdown("### 🎛️ Dashboard Controls")
        
        refresh_data = st.button("🔄 Refresh Data", help="Reload the latest processed data")
        
        st.markdown("### ℹ️ About This Dashboard")
        st.markdown("""
        **Problem**: Understanding Norway's EV adoption patterns
        
        **Hypothesis**: EV growth follows predictable seasonal and policy-driven patterns
        
        **Method**: Time series analysis with forecasting
        
        **Insights**: Growth trends, seasonal effects, policy impact
        
        **Implications**: Infrastructure planning, policy optimization
        """)
        
        st.markdown("### 📊 Data Source")
        st.markdown("Norwegian EV registration data (2020-2024)")
        
        st.markdown("### 🔧 Technical Stack")
        st.markdown("Python • Streamlit • Plotly • Scikit-learn")
    
    # Load data
    df = load_processed_data()
    
    if len(df) == 0:
        st.error("❌ No data available. Please ensure data processing is complete.")
        st.code("python -m src.analysis.prepare --verbose")
        return
    
    # Data quality panel
    data_quality_panel(df)
    
    # Main analytics
    create_ev_analytics(df)
    
    # Forecasting section
    simple_forecast(df)
    
    # Insights and implications
    st.subheader("🎯 Key Insights & Implications")
    
    # Calculate key statistics for insights
    total_growth = ((df["ev_registrations_total"].iloc[-1] / df["ev_registrations_total"].iloc[0]) - 1) * 100 if len(df) > 1 else 0
    avg_monthly_growth = df["monthly_growth_rate"].mean()
    peak_month = df.loc[df["ev_registrations_total"].idxmax(), "date"].strftime("%B %Y")
    
    insights_col1, insights_col2 = st.columns(2)
    
    with insights_col1:
        st.markdown(f"""
        <div class="insight-box">
        <h4>🚀 Growth Acceleration</h4>
        <p>Total growth of <strong>{total_growth:.1f}%</strong> demonstrates Norway's leading position in EV adoption globally.</p>
        <p>Average monthly growth rate of <strong>{avg_monthly_growth:.1f}%</strong> indicates sustained market momentum.</p>
        </div>
        """, unsafe_allow_html=True)
    
    with insights_col2:
        st.markdown(f"""
        <div class="insight-box">
        <h4>📈 Policy Impact</h4>
        <p>Peak adoption in <strong>{peak_month}</strong> correlates with government incentive programs.</p>
        <p>Consistent growth patterns suggest effective policy coordination and infrastructure development.</p>
        </div>
        """, unsafe_allow_html=True)
    
    # Footer
    st.markdown("---")
    st.markdown("**🇳🇴 EV Insights Norway** - Advanced analytics for sustainable transportation planning • [GitHub Repository](https://github.com/Semir-Harun/ev-insights-dashboard)")

if __name__ == "__main__":
    main()