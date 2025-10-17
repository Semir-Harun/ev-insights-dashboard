"""
EV Insights Dashboard - Data Processing Pipeline
Electric Vehicle Adoption Analytics for Norway

This module processes Norwegian EV registration data to generate
actionable insights about electric vehicle adoption patterns.
"""

import argparse
import pandas as pd
from pathlib import Path


def load_raw(filename):
    """Load raw EV registration data"""
    raw_path = Path(__file__).resolve().parents[2] / "data" / "raw" / filename
    print(f"📊 Processing EV registration data from {raw_path}")
    return pd.read_csv(raw_path)


def build_ev_metrics(df):
    """
    Build comprehensive EV registration metrics with growth analysis
    
    Transforms raw EV registration data into analytical metrics including:
    - Monthly aggregations (total, mean, max registrations)
    - Growth rate calculations
    - Seasonal pattern analysis
    - Trend identification
    
    Args:
        df (pd.DataFrame): Raw EV registration data
        
    Returns:
        pd.DataFrame: Processed monthly metrics with growth analysis
    """
    # Data preparation
    df["date"] = pd.to_datetime(df["date"])
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month
    df["season"] = df["month"].map({
        12: "Winter", 1: "Winter", 2: "Winter",
        3: "Spring", 4: "Spring", 5: "Spring", 
        6: "Summer", 7: "Summer", 8: "Summer",
        9: "Autumn", 10: "Autumn", 11: "Autumn"
    })
    
    # Monthly aggregation
    monthly = df.groupby("date").agg({
        "value": ["sum", "mean", "max", "count"]
    }).round(1)
    monthly.columns = ["ev_registrations_total", "ev_registrations_mean", "ev_registrations_max", "ev_registrations_count"]
    monthly = monthly.reset_index()
    
    # Growth rate calculations
    monthly["monthly_growth_rate"] = monthly["ev_registrations_total"].pct_change() * 100
    monthly["monthly_growth_rate"] = monthly["monthly_growth_rate"].fillna(0).round(1)
    
    # Rolling 3-month average for trend smoothing
    monthly["rolling_3m_avg"] = monthly["ev_registrations_total"].rolling(window=3, center=True).mean().round(1)
    
    # Year-over-year growth calculation
    monthly["year"] = monthly["date"].dt.year
    monthly["month"] = monthly["date"].dt.month
    monthly["season"] = monthly["month"].map({
        12: "Winter", 1: "Winter", 2: "Winter",
        3: "Spring", 4: "Spring", 5: "Spring", 
        6: "Summer", 7: "Summer", 8: "Summer",
        9: "Autumn", 10: "Autumn", 11: "Autumn"
    })
    
    # Calculate yearly growth for same month
    monthly = monthly.sort_values("date")
    monthly["yoy_growth_rate"] = monthly.groupby("month")["ev_registrations_total"].pct_change(periods=1) * 100
    monthly["yoy_growth_rate"] = monthly["yoy_growth_rate"].fillna(0).round(1)
    
    # Add trend classification
    monthly["trend_classification"] = monthly["monthly_growth_rate"].apply(lambda x: 
        "Strong Growth" if x > 5 else
        "Moderate Growth" if x > 0 else  
        "Declining" if x < -5 else
        "Stable"
    )
    
    return monthly


def save_processed(df, filename):
    """Save processed data to file"""
    processed_path = Path(__file__).resolve().parents[2] / "data" / "processed" / filename
    df.to_csv(processed_path, index=False)
    print(f"✅ Processed data saved to {processed_path}")
    print(f"📈 Dataset contains {len(df)} monthly records")
    return processed_path


def main():
    """Main processing pipeline for EV insights"""
    parser = argparse.ArgumentParser(description="Process Norwegian EV registration data")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    args = parser.parse_args()
    
    if args.verbose:
        print("🚗 EV Insights Dashboard - Data Processing Pipeline")
        print("📊 Loading and processing Norwegian EV registration data...")
    
    try:
        # Load raw data
        df_raw = load_raw("norwegian_ev_registrations.csv")
        
        if args.verbose:
            print(f"📋 Raw data loaded: {len(df_raw)} records")
            print(f"📅 Date range: {df_raw['date'].min()} to {df_raw['date'].max()}")
            print(f"🏙️ Regions: {df_raw['region'].unique()}")
            print(f"🚗 Vehicle types: {df_raw['vehicle_type'].unique()}")
        
        # Process data
        df_processed = build_ev_metrics(df_raw)
        
        # Save results
        output_path = save_processed(df_processed, "ev_insights_processed.csv")
        
        if args.verbose:
            print("\n📊 Processing Summary:")
            print(f"   • Total registrations tracked: {df_processed['ev_registrations_total'].sum():,.0f}")
            print(f"   • Peak month: {df_processed.loc[df_processed['ev_registrations_total'].idxmax(), 'date'].strftime('%B %Y')}")
            print(f"   • Average monthly growth: {df_processed['monthly_growth_rate'].mean():.1f}%")
            print(f"   • Strongest growth period: {df_processed.loc[df_processed['monthly_growth_rate'].idxmax(), 'date'].strftime('%B %Y')}")
            
        print(f"\n🎯 Ready for dashboard analysis!")
        print(f"   Run: streamlit run src/app/streamlit_app.py")
        
    except FileNotFoundError as e:
        print(f"❌ Error: Could not find data file - {e}")
        print("💡 Ensure 'norwegian_ev_registrations.csv' exists in data/raw/")
    except Exception as e:
        print(f"❌ Processing error: {e}")


if __name__ == "__main__":
    main()