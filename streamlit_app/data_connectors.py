"""
Data connectors for fetching real evaluation data from various sources.

This module provides connectors for:
- Snowflake
- PostgreSQL/MySQL
- CSV files
- REST APIs
"""

import pandas as pd
from datetime import datetime, timedelta
import os
from typing import Optional

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def get_snowflake_connection():
    """Get Snowflake connection from environment variables."""
    try:
        import snowflake.connector
    except ImportError:
        raise ImportError(
            "snowflake-connector-python not installed. "
            "Install it with: pip install snowflake-connector-python"
        )
    
    return snowflake.connector.connect(
        user=os.getenv('SNOWFLAKE_USER'),
        password=os.getenv('SNOWFLAKE_PASSWORD'),
        account=os.getenv('SNOWFLAKE_ACCOUNT'),
        warehouse=os.getenv('SNOWFLAKE_WAREHOUSE'),
        database=os.getenv('SNOWFLAKE_DATABASE'),
        schema=os.getenv('SNOWFLAKE_SCHEMA')
    )


def get_real_evaluation_data_snowflake(days: int = 30) -> pd.DataFrame:
    """
    Fetch real evaluation data from Snowflake.
    
    Args:
        days: Number of days of data to retrieve
        
    Returns:
        DataFrame with evaluation results
    """
    conn = get_snowflake_connection()
    cursor = conn.cursor()
    
    try:
        query = f"""
        SELECT 
            timestamp as date,
            evaluation_type,
            score,
            trace_id
        FROM evaluation_results
        WHERE timestamp >= CURRENT_DATE - {days}
        ORDER BY timestamp DESC
        """
        
        cursor.execute(query)
        results = cursor.fetchall()
        
        if not results:
            return pd.DataFrame(columns=['date', 'evaluation_type', 'score', 'trace_id'])
        
        df = pd.DataFrame(
            results,
            columns=['date', 'evaluation_type', 'score', 'trace_id']
        )
        
        # Ensure date is datetime
        df['date'] = pd.to_datetime(df['date'])
        
        return df
        
    finally:
        cursor.close()
        conn.close()


def get_postgres_connection():
    """Get PostgreSQL connection."""
    try:
        import psycopg2
    except ImportError:
        raise ImportError(
            "psycopg2 not installed. Install it with: pip install psycopg2-binary"
        )
    
    return psycopg2.connect(
        host=os.getenv('POSTGRES_HOST'),
        database=os.getenv('POSTGRES_DATABASE'),
        user=os.getenv('POSTGRES_USER'),
        password=os.getenv('POSTGRES_PASSWORD'),
        port=os.getenv('POSTGRES_PORT', 5432)
    )


def get_real_evaluation_data_postgres(days: int = 30) -> pd.DataFrame:
    """Fetch real evaluation data from PostgreSQL."""
    conn = get_postgres_connection()
    
    try:
        query = f"""
        SELECT 
            timestamp as date,
            evaluation_type,
            score,
            trace_id
        FROM evaluation_results
        WHERE timestamp >= NOW() - INTERVAL '{days} days'
        ORDER BY timestamp DESC
        """
        
        df = pd.read_sql_query(query, conn)
        
        if len(df) == 0:
            return pd.DataFrame(columns=['date', 'evaluation_type', 'score', 'trace_id'])
        
        # Ensure date is datetime
        df['date'] = pd.to_datetime(df['date'])
        
        return df
        
    finally:
        conn.close()


def get_csv_evaluation_data(csv_path: str = "evaluation_results.csv", days: int = 30) -> pd.DataFrame:
    """
    Load evaluation data from CSV file.
    
    Args:
        csv_path: Path to CSV file
        days: Number of days of data to retrieve
        
    Returns:
        DataFrame with evaluation results
    """
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"CSV file not found: {csv_path}")
    
    df = pd.read_csv(csv_path)
    
    # Convert timestamp column
    if 'timestamp' in df.columns:
        df['date'] = pd.to_datetime(df['timestamp'])
    elif 'date' in df.columns:
        df['date'] = pd.to_datetime(df['date'])
    else:
        raise ValueError("CSV must have 'timestamp' or 'date' column")
    
    # Filter by date range
    cutoff_date = datetime.now() - timedelta(days=days)
    df = df[df['date'] >= cutoff_date]
    
    # Ensure required columns exist
    required_cols = ['date', 'evaluation_type', 'score', 'trace_id']
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        raise ValueError(f"CSV missing required columns: {missing_cols}")
    
    return df[required_cols]


def get_api_evaluation_data(api_url: Optional[str] = None, days: int = 30) -> pd.DataFrame:
    """
    Fetch evaluation data from REST API.
    
    Args:
        api_url: API endpoint URL (or use API_URL env var)
        days: Number of days of data to retrieve
        
    Returns:
        DataFrame with evaluation results
    """
    try:
        import requests
    except ImportError:
        raise ImportError("requests not installed. Install it with: pip install requests")
    
    url = api_url or os.getenv('API_URL')
    if not url:
        raise ValueError("API URL required. Set API_URL env var or pass api_url parameter")
    
    params = {
        'days': days,
        'format': 'json'
    }
    
    headers = {
        'Authorization': f"Bearer {os.getenv('API_TOKEN', '')}"
    }
    
    response = requests.get(url, params=params, headers=headers, timeout=30)
    response.raise_for_status()
    
    data = response.json()
    
    if 'results' not in data:
        raise ValueError("API response must have 'results' key")
    
    df = pd.DataFrame(data['results'])
    
    # Convert timestamp
    if 'timestamp' in df.columns:
        df['date'] = pd.to_datetime(df['timestamp'])
    elif 'date' in df.columns:
        df['date'] = pd.to_datetime(df['date'])
    else:
        raise ValueError("API response must have 'timestamp' or 'date' field")
    
    # Ensure required columns
    required_cols = ['date', 'evaluation_type', 'score', 'trace_id']
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        raise ValueError(f"API response missing required columns: {missing_cols}")
    
    return df[required_cols]


def get_evaluation_data_with_fallback(days: int = 30, fallback_to_sample=True):
    """
    Get evaluation data from the best available source with fallback.
    
    Tries sources in order: Snowflake -> PostgreSQL -> CSV -> API -> Sample Data
    
    Args:
        days: Number of days of data to retrieve
        fallback_to_sample: Whether to fallback to sample data if all sources fail
        
    Returns:
        Tuple of (DataFrame, source_name)
    """
    # Try Snowflake first
    if all(os.getenv(k) for k in ['SNOWFLAKE_ACCOUNT', 'SNOWFLAKE_USER', 'SNOWFLAKE_PASSWORD']):
        try:
            df = get_real_evaluation_data_snowflake(days)
            if len(df) > 0:
                return df, "Snowflake"
        except Exception as e:
            pass
    
    # Try PostgreSQL
    if all(os.getenv(k) for k in ['POSTGRES_HOST', 'POSTGRES_DATABASE', 'POSTGRES_USER']):
        try:
            df = get_real_evaluation_data_postgres(days)
            if len(df) > 0:
                return df, "PostgreSQL"
        except Exception as e:
            pass
    
    # Try CSV
    csv_paths = [
        "evaluation_results.csv",
        os.path.join(os.path.dirname(__file__), "..", "evaluation_results.csv"),  # Project root
        "data/evaluation_results.csv",
        os.path.join(os.path.dirname(__file__), "evaluation_results.csv")
    ]
    for csv_path in csv_paths:
        try:
            df = get_csv_evaluation_data(csv_path, days)
            if len(df) > 0:
                return df, f"CSV ({csv_path})"
        except Exception:
            continue
    
    # Try API
    if os.getenv('API_URL'):
        try:
            df = get_api_evaluation_data(days=days)
            if len(df) > 0:
                return df, "REST API"
        except Exception:
            pass
    
    # Fallback to sample data
    if fallback_to_sample:
        from streamlit_app.app import generate_sample_data
        return generate_sample_data(days), "Sample Data"
    
    raise ValueError("No data source available and fallback disabled")
