"""
Production-Ready LLM-as-Judge Monitoring System - Streamlit App

A comprehensive real-time monitoring and evaluation system that allows users to:
- Connect to multiple database sources (Snowflake, PostgreSQL, CSV, APIs)
- Run LLM-as-judge evaluations in real-time
- Monitor agent performance with alerts and dashboards
- Configure evaluation templates and thresholds
- View evaluation history and analytics
"""

import os
# Fix orjson issue - set environment variable BEFORE importing plotly
os.environ['PLOTLY_JSON_ENGINE'] = 'json'

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import json
from typing import Dict, List, Optional, Tuple
import time
from pathlib import Path
import sys
import importlib.util

# Additional fix for orjson compatibility
try:
    import plotly.io as pio
    if hasattr(pio.json, 'config'):
        pio.json.config.default_engine = 'json'
except (ImportError, AttributeError):
    pass

# Import our modules
# Add parent directory to path to allow imports
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# Import using direct file loading to avoid package issues
eval_engine_path = project_root / "code" / "evaluation_engine.py"
eval_templates_path = project_root / "code" / "evaluation_templates.py"

if eval_engine_path.exists():
    spec = importlib.util.spec_from_file_location("evaluation_engine", eval_engine_path)
    eval_engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(eval_engine)
    EvaluationEngine = eval_engine.EvaluationEngine
    GroqLLMClient = eval_engine.GroqLLMClient
    EvaluationResult = eval_engine.EvaluationResult
else:
    raise ImportError(f"Cannot find evaluation_engine.py at {eval_engine_path}")

if eval_templates_path.exists():
    spec = importlib.util.spec_from_file_location("evaluation_templates", eval_templates_path)
    eval_templates = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(eval_templates)
    COMPLETION_SCORE_TEMPLATE = eval_templates.COMPLETION_SCORE_TEMPLATE
    PROMPT_ADHERENCE_TEMPLATE = eval_templates.PROMPT_ADHERENCE_TEMPLATE
    ANSWER_RELEVANCE_TEMPLATE = eval_templates.ANSWER_RELEVANCE_TEMPLATE
else:
    raise ImportError(f"Cannot find evaluation_templates.py at {eval_templates_path}")

# Import data connectors
data_connectors_path = Path(__file__).parent / "data_connectors.py"
if data_connectors_path.exists():
    spec = importlib.util.spec_from_file_location("data_connectors", data_connectors_path)
    data_connectors = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(data_connectors)
    get_evaluation_data_with_fallback = data_connectors.get_evaluation_data_with_fallback
    get_snowflake_connection = data_connectors.get_snowflake_connection
    get_postgres_connection = data_connectors.get_postgres_connection
else:
    # Fallback if data_connectors doesn't exist
    def get_evaluation_data_with_fallback(*args, **kwargs):
        return pd.DataFrame(), "Sample Data"
    def get_snowflake_connection():
        raise NotImplementedError("Snowflake connection not available")
    def get_postgres_connection():
        raise NotImplementedError("PostgreSQL connection not available")

# Page configuration
st.set_page_config(
    page_title="LLM-as-Judge Monitoring System",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'evaluation_engine' not in st.session_state:
    st.session_state.evaluation_engine = None
if 'db_connected' not in st.session_state:
    st.session_state.db_connected = False
if 'db_type' not in st.session_state:
    st.session_state.db_type = None
if 'evaluation_history' not in st.session_state:
    st.session_state.evaluation_history = []
if 'alerts' not in st.session_state:
    st.session_state.alerts = []
if 'config' not in st.session_state:
    st.session_state.config = {
        'groq_api_key': os.getenv('GROQ_API_KEY', ''),
        'groq_model': os.getenv('GROQ_MODEL', 'llama-3.3-70b-versatile'),
        'alert_thresholds': {
            'completion_score': 3.0,
            'prompt_adherence': 3.0,
            'answer_relevance': 3.0
        }
    }

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 1rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .alert-box {
        background-color: #fff3cd;
        border: 1px solid #ffc107;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 1rem 0;
    }
    .success-box {
        background-color: #d4edda;
        border: 1px solid #28a745;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 1rem 0;
    }
    .stButton>button {
        width: 100%;
    }
</style>
""", unsafe_allow_html=True)


def initialize_evaluation_engine():
    """Initialize the evaluation engine with Groq."""
    if not st.session_state.config['groq_api_key']:
        st.error("⚠️ Groq API key not configured. Please set it in Configuration.")
        return None
    
    try:
        llm_client = GroqLLMClient(
            model_name=st.session_state.config['groq_model'],
            api_key=st.session_state.config['groq_api_key']
        )
        engine = EvaluationEngine(llm_client)
        return engine
    except Exception as e:
        st.error(f"Failed to initialize evaluation engine: {e}")
        return None


def test_database_connection(db_type: str, config: Dict) -> Tuple[bool, str]:
    """Test database connection."""
    try:
        if db_type == "Snowflake":
            conn = get_snowflake_connection()
            conn.close()
            return True, "Connection successful!"
        elif db_type == "PostgreSQL":
            conn = get_postgres_connection()
            conn.close()
            return True, "Connection successful!"
        elif db_type == "CSV":
            csv_path = config.get('csv_path', 'evaluation_results.csv')
            if os.path.exists(csv_path):
                return True, f"CSV file found: {csv_path}"
            else:
                return False, f"CSV file not found: {csv_path}"
        elif db_type == "API":
            # Test API connection
            import requests
            url = config.get('api_url', '')
            if url:
                response = requests.get(url, timeout=5)
                if response.status_code == 200:
                    return True, "API connection successful!"
                else:
                    return False, f"API returned status {response.status_code}"
            else:
                return False, "API URL not configured"
        return False, "Unknown database type"
    except Exception as e:
        return False, f"Connection failed: {str(e)}"


def run_evaluation(prompt: str, completion: str, eval_types: List[str]) -> Dict:
    """Run LLM-as-judge evaluation."""
    if not st.session_state.evaluation_engine:
        st.error("Evaluation engine not initialized. Please configure Groq API key.")
        return {}
    
    results = {}
    for eval_type in eval_types:
        try:
            # Get appropriate template
            if eval_type == 'completion_score':
                template = COMPLETION_SCORE_TEMPLATE
            elif eval_type == 'prompt_adherence':
                template = PROMPT_ADHERENCE_TEMPLATE
            elif eval_type == 'answer_relevance':
                template = ANSWER_RELEVANCE_TEMPLATE
            else:
                continue
            
            # Run evaluation using the evaluation engine's method
            # Create a temporary trace_id for manual evaluations
            trace_id = f"manual_{int(time.time())}_{eval_type}"
            
            # Use the evaluation engine's internal method
            result = st.session_state.evaluation_engine._run_evaluation(
                template=template,
                prompt=prompt,
                completion=completion,
                trace_id=trace_id,
                eval_type=eval_type
            )
            
            results[eval_type] = {
                'score': result.score,
                'reasoning': result.reasoning,
                'timestamp': result.timestamp.isoformat()
            }
            
            # Check for alerts
            threshold = st.session_state.config['alert_thresholds'].get(eval_type, 3.0)
            if result.score < threshold:
                alert = {
                    'timestamp': datetime.now().isoformat(),
                    'type': eval_type,
                    'score': result.score,
                    'threshold': threshold,
                    'reasoning': result.reasoning[:200]
                }
                st.session_state.alerts.append(alert)
                
        except Exception as e:
            st.error(f"Evaluation failed for {eval_type}: {e}")
            results[eval_type] = {'error': str(e)}
    
    return results


def main():
    """Main application."""
    # Header
    st.markdown('<div class="main-header">⚖️ LLM-as-Judge Monitoring System</div>', unsafe_allow_html=True)
    st.markdown("**Production-Ready Real-Time AI Agent Evaluation & Monitoring**")
    
    # Sidebar Navigation
    with st.sidebar:
        st.header("Navigation")
        page = st.radio(
            "Select Page",
            ["🏠 Dashboard", "🔌 Database Connection", "⚖️ Real-Time Evaluation", 
             "📊 Evaluation History", "⚙️ Configuration", "🚨 Alerts"]
        )
        
        st.markdown("---")
        st.header("Quick Stats")
        if st.session_state.evaluation_history:
            st.metric("Total Evaluations", len(st.session_state.evaluation_history))
            st.metric("Active Alerts", len(st.session_state.alerts))
        else:
            st.info("No evaluations yet")
    
    # Page routing
    if page == "🏠 Dashboard":
        show_dashboard()
    elif page == "🔌 Database Connection":
        show_database_connection()
    elif page == "⚖️ Real-Time Evaluation":
        show_realtime_evaluation()
    elif page == "📊 Evaluation History":
        show_evaluation_history()
    elif page == "⚙️ Configuration":
        show_configuration()
    elif page == "🚨 Alerts":
        show_alerts()


def show_dashboard():
    """Main dashboard view."""
    st.header("📊 Monitoring Dashboard")
    
    # Get data
    try:
        df, source = get_evaluation_data_with_fallback(days=30)
        if source != "Sample Data":
            st.success(f"✅ Connected to: {source}")
        else:
            st.info("ℹ️ Using sample data. Connect to a database to see real results.")
    except Exception as e:
        st.warning(f"⚠️ Could not load data: {e}")
        df = pd.DataFrame()
    
    if len(df) == 0:
        st.info("No evaluation data available. Run some evaluations or connect to a database.")
        return
    
    # Metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        avg_score = df['score'].mean()
        st.metric("Average Score", f"{avg_score:.2f}")
    
    with col2:
        total_evaluations = len(df)
        st.metric("Total Evaluations", total_evaluations)
    
    with col3:
        threshold = st.session_state.config['alert_thresholds'].get('completion_score', 3.0)
        alerts = len(df[df['score'] < threshold])
        st.metric("Alerts", alerts, delta=f"-{total_evaluations - alerts}")
    
    with col4:
        alert_rate = (alerts / total_evaluations * 100) if total_evaluations > 0 else 0
        st.metric("Alert Rate", f"{alert_rate:.1f}%")
    
    # Charts
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Score Trends")
        fig = px.line(
            df, 
            x='date', 
            y='score', 
            color='evaluation_type',
            title='Evaluation Scores Over Time',
            markers=True
        )
        fig.add_hline(
            y=threshold, 
            line_dash="dash", 
            line_color="red",
            annotation_text=f"Threshold ({threshold})"
        )
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("Score Distribution")
        fig = px.histogram(
            df,
            x='score',
            color='evaluation_type',
            nbins=20,
            title='Score Distribution',
            barmode='overlay',
            opacity=0.7
        )
        fig.add_vline(
            x=threshold,
            line_dash="dash",
            line_color="red"
        )
        st.plotly_chart(fig, use_container_width=True)
    
    # Recent evaluations table
    st.subheader("Recent Evaluations")
    recent_df = df.tail(20)[['date', 'evaluation_type', 'score', 'trace_id']]
    st.dataframe(recent_df, use_container_width=True)


def show_database_connection():
    """Database connection configuration."""
    st.header("🔌 Database Connection")
    
    st.info("""
    Connect to your database to load evaluation results. Supported sources:
    - **Snowflake**: Data warehouse for large-scale deployments
    - **PostgreSQL**: Traditional SQL database
    - **CSV**: Local CSV files
    - **REST API**: HTTP API endpoints
    """)
    
    db_type = st.selectbox(
        "Select Database Type",
        ["Snowflake", "PostgreSQL", "CSV", "API"]
    )
    
    if db_type == "Snowflake":
        st.subheader("Snowflake Configuration")
        col1, col2 = st.columns(2)
        
        with col1:
            snowflake_account = st.text_input("Account", value=os.getenv('SNOWFLAKE_ACCOUNT', ''))
            snowflake_user = st.text_input("User", value=os.getenv('SNOWFLAKE_USER', ''))
            snowflake_password = st.text_input("Password", type="password", value=os.getenv('SNOWFLAKE_PASSWORD', ''))
        
        with col2:
            snowflake_warehouse = st.text_input("Warehouse", value=os.getenv('SNOWFLAKE_WAREHOUSE', ''))
            snowflake_database = st.text_input("Database", value=os.getenv('SNOWFLAKE_DATABASE', ''))
            snowflake_schema = st.text_input("Schema", value=os.getenv('SNOWFLAKE_SCHEMA', ''))
        
        if st.button("Test Connection", type="primary"):
            config = {
                'SNOWFLAKE_ACCOUNT': snowflake_account,
                'SNOWFLAKE_USER': snowflake_user,
                'SNOWFLAKE_PASSWORD': snowflake_password,
                'SNOWFLAKE_WAREHOUSE': snowflake_warehouse,
                'SNOWFLAKE_DATABASE': snowflake_database,
                'SNOWFLAKE_SCHEMA': snowflake_schema
            }
            # Set environment variables temporarily
            for key, value in config.items():
                if value:
                    os.environ[key] = value
            
            success, message = test_database_connection("Snowflake", config)
            if success:
                st.success(f"✅ {message}")
                st.session_state.db_connected = True
                st.session_state.db_type = "Snowflake"
            else:
                st.error(f"❌ {message}")
    
    elif db_type == "PostgreSQL":
        st.subheader("PostgreSQL Configuration")
        col1, col2 = st.columns(2)
        
        with col1:
            postgres_host = st.text_input("Host", value=os.getenv('POSTGRES_HOST', 'localhost'))
            postgres_database = st.text_input("Database", value=os.getenv('POSTGRES_DATABASE', ''))
            postgres_user = st.text_input("User", value=os.getenv('POSTGRES_USER', ''))
        
        with col2:
            postgres_password = st.text_input("Password", type="password", value=os.getenv('POSTGRES_PASSWORD', ''))
            postgres_port = st.number_input("Port", value=int(os.getenv('POSTGRES_PORT', 5432)))
        
        if st.button("Test Connection", type="primary"):
            config = {
                'POSTGRES_HOST': postgres_host,
                'POSTGRES_DATABASE': postgres_database,
                'POSTGRES_USER': postgres_user,
                'POSTGRES_PASSWORD': postgres_password,
                'POSTGRES_PORT': str(postgres_port)
            }
            for key, value in config.items():
                if value:
                    os.environ[key] = value
            
            success, message = test_database_connection("PostgreSQL", config)
            if success:
                st.success(f"✅ {message}")
                st.session_state.db_connected = True
                st.session_state.db_type = "PostgreSQL"
            else:
                st.error(f"❌ {message}")
    
    elif db_type == "CSV":
        st.subheader("CSV File Configuration")
        csv_path = st.text_input("CSV File Path", value="evaluation_results.csv")
        
        if st.button("Test Connection", type="primary"):
            success, message = test_database_connection("CSV", {'csv_path': csv_path})
            if success:
                st.success(f"✅ {message}")
                st.session_state.db_connected = True
                st.session_state.db_type = "CSV"
            else:
                st.error(f"❌ {message}")
    
    elif db_type == "API":
        st.subheader("REST API Configuration")
        api_url = st.text_input("API URL", value=os.getenv('API_URL', ''))
        api_token = st.text_input("API Token", type="password", value=os.getenv('API_TOKEN', ''))
        
        if st.button("Test Connection", type="primary"):
            config = {'api_url': api_url, 'api_token': api_token}
            if api_token:
                os.environ['API_TOKEN'] = api_token
            if api_url:
                os.environ['API_URL'] = api_url
            
            success, message = test_database_connection("API", config)
            if success:
                st.success(f"✅ {message}")
                st.session_state.db_connected = True
                st.session_state.db_type = "API"
            else:
                st.error(f"❌ {message}")


def show_realtime_evaluation():
    """Real-time LLM-as-judge evaluation interface."""
    st.header("⚖️ Real-Time LLM-as-Judge Evaluation")
    
    # Initialize engine if needed
    if not st.session_state.evaluation_engine:
        if st.session_state.config['groq_api_key']:
            st.session_state.evaluation_engine = initialize_evaluation_engine()
        else:
            st.warning("⚠️ Please configure Groq API key in Configuration page first.")
            return
    
    # Evaluation input
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Input")
        prompt = st.text_area(
            "Task/Prompt:",
            height=150,
            placeholder="Enter the task or prompt given to the AI agent..."
        )
        
        completion = st.text_area(
            "Agent Output (JSON or Text):",
            height=200,
            placeholder='{"rule_type": "cross_field", "description": "...", ...}'
        )
    
    with col2:
        st.subheader("Evaluation Configuration")
        eval_types = st.multiselect(
            "Evaluation Types",
            ['completion_score', 'prompt_adherence', 'answer_relevance'],
            default=['completion_score', 'prompt_adherence']
        )
        
        st.markdown("---")
        st.subheader("Results")
        
        if st.button("🚀 Run Evaluation", type="primary", use_container_width=True):
            if not prompt or not completion:
                st.error("Please provide both prompt and completion.")
                return
            
            with st.spinner("Running LLM-as-judge evaluation..."):
                results = run_evaluation(prompt, completion, eval_types)
            
            if results:
                # Display results
                for eval_type, result in results.items():
                    if 'error' in result:
                        st.error(f"**{eval_type}**: {result['error']}")
                        continue
                    
                    score = result['score']
                    reasoning = result['reasoning']
                    threshold = st.session_state.config['alert_thresholds'].get(eval_type, 3.0)
                    
                    st.markdown(f"### {eval_type.replace('_', ' ').title()}")
                    
                    # Score display
                    col_a, col_b = st.columns([1, 3])
                    with col_a:
                        st.metric("Score", f"{score:.1f}/5.0")
                    with col_b:
                        if score >= 4:
                            st.success("✅ Good")
                        elif score >= threshold:
                            st.warning("⚠️ Acceptable")
                        else:
                            st.error("❌ Alert - Below Threshold")
                    
                    # Reasoning
                    with st.expander("View Reasoning"):
                        st.write(reasoning)
                    
                    # Store in history
                    eval_record = {
                        'timestamp': datetime.now().isoformat(),
                        'eval_type': eval_type,
                        'score': score,
                        'reasoning': reasoning,
                        'prompt': prompt[:200],
                        'completion': completion[:200]
                    }
                    st.session_state.evaluation_history.append(eval_record)
                    
                    st.markdown("---")
                
                st.success("✅ Evaluation completed!")
            else:
                st.error("Evaluation failed. Check configuration.")


def show_evaluation_history():
    """View evaluation history."""
    st.header("📊 Evaluation History")
    
    if not st.session_state.evaluation_history:
        st.info("No evaluation history yet. Run some evaluations in the Real-Time Evaluation page.")
        return
    
    # Convert to DataFrame
    df = pd.DataFrame(st.session_state.evaluation_history)
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    
    # Filters
    col1, col2, col3 = st.columns(3)
    with col1:
        eval_type_filter = st.multiselect(
            "Filter by Type",
            df['eval_type'].unique(),
            default=df['eval_type'].unique()
        )
    with col2:
        date_range = st.date_input(
            "Date Range",
            value=(df['timestamp'].min().date(), df['timestamp'].max().date())
        )
    with col3:
        min_score = st.slider("Minimum Score", 0.0, 5.0, 0.0)
    
    # Apply filters
    filtered_df = df[
        (df['eval_type'].isin(eval_type_filter)) &
        (df['timestamp'].dt.date >= date_range[0]) &
        (df['timestamp'].dt.date <= date_range[1]) &
        (df['score'] >= min_score)
    ]
    
    # Statistics
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Evaluations", len(filtered_df))
    with col2:
        st.metric("Average Score", f"{filtered_df['score'].mean():.2f}")
    with col3:
        threshold = st.session_state.config['alert_thresholds'].get('completion_score', 3.0)
        alerts_count = len(filtered_df[filtered_df['score'] < threshold])
        st.metric("Alerts", alerts_count)
    
    # Chart
    if len(filtered_df) > 0:
        fig = px.line(
            filtered_df,
            x='timestamp',
            y='score',
            color='eval_type',
            title='Evaluation Score History',
            markers=True
        )
        fig.add_hline(
            y=threshold,
            line_dash="dash",
            line_color="red",
            annotation_text="Threshold"
        )
        st.plotly_chart(fig, use_container_width=True)
    
    # Table
    st.subheader("Evaluation Details")
    display_df = filtered_df[['timestamp', 'eval_type', 'score', 'prompt', 'completion']].copy()
    st.dataframe(display_df, use_container_width=True)
    
    # Export button
    if st.button("📥 Export to CSV"):
        csv = filtered_df.to_csv(index=False)
        st.download_button(
            label="Download CSV",
            data=csv,
            file_name=f"evaluations_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv"
        )


def show_configuration():
    """Configuration page."""
    st.header("⚙️ Configuration")
    
    # Groq Configuration
    st.subheader("Groq LLM Configuration")
    groq_api_key = st.text_input(
        "Groq API Key",
        type="password",
        value=st.session_state.config['groq_api_key'],
        help="Get your API key from https://console.groq.com/"
    )
    
    groq_model = st.selectbox(
        "Groq Model",
        ['llama-3.3-70b-versatile', 'llama-3.1-70b-versatile', 'mixtral-8x7b-32768'],
        index=0 if st.session_state.config['groq_model'] == 'llama-3.3-70b-versatile' else 1
    )
    
    if st.button("Save Groq Configuration", type="primary"):
        st.session_state.config['groq_api_key'] = groq_api_key
        st.session_state.config['groq_model'] = groq_model
        os.environ['GROQ_API_KEY'] = groq_api_key
        os.environ['GROQ_MODEL'] = groq_model
        
        # Reinitialize engine
        st.session_state.evaluation_engine = initialize_evaluation_engine()
        if st.session_state.evaluation_engine:
            st.success("✅ Groq configuration saved and engine initialized!")
        else:
            st.error("❌ Failed to initialize engine. Check API key.")
    
    # Alert Thresholds
    st.subheader("Alert Thresholds")
    st.info("Set the minimum score threshold for each evaluation type. Scores below threshold will trigger alerts.")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        completion_threshold = st.slider(
            "Completion Score",
            0.0, 5.0,
            value=st.session_state.config['alert_thresholds']['completion_score'],
            step=0.1
        )
    
    with col2:
        adherence_threshold = st.slider(
            "Prompt Adherence",
            0.0, 5.0,
            value=st.session_state.config['alert_thresholds']['prompt_adherence'],
            step=0.1
        )
    
    with col3:
        relevance_threshold = st.slider(
            "Answer Relevance",
            0.0, 5.0,
            value=st.session_state.config['alert_thresholds']['answer_relevance'],
            step=0.1
        )
    
    if st.button("Save Alert Thresholds", type="primary"):
        st.session_state.config['alert_thresholds'] = {
            'completion_score': completion_threshold,
            'prompt_adherence': adherence_threshold,
            'answer_relevance': relevance_threshold
        }
        st.success("✅ Alert thresholds saved!")
    
    # Export/Import Configuration
    st.subheader("Configuration Management")
    col1, col2 = st.columns(2)
    
    with col1:
        config_json = json.dumps(st.session_state.config, indent=2)
        st.download_button(
            "📥 Export Configuration",
            config_json,
            file_name="monitoring_config.json",
            mime="application/json"
        )
    
    with col2:
        uploaded_file = st.file_uploader("📤 Import Configuration", type=['json'])
        if uploaded_file:
            try:
                imported_config = json.load(uploaded_file)
                st.session_state.config.update(imported_config)
                st.success("✅ Configuration imported!")
                st.rerun()
            except Exception as e:
                st.error(f"Failed to import configuration: {e}")


def show_alerts():
    """Alerts management page."""
    st.header("🚨 Alerts")
    
    # Get alerts from history
    threshold = st.session_state.config['alert_thresholds'].get('completion_score', 3.0)
    
    if st.session_state.evaluation_history:
        alerts_df = pd.DataFrame(st.session_state.evaluation_history)
        alerts_df = alerts_df[alerts_df['score'] < threshold].copy()
        alerts_df = alerts_df.sort_values('timestamp', ascending=False)
    else:
        alerts_df = pd.DataFrame()
    
    # Session state alerts (from real-time evaluations)
    if st.session_state.alerts:
        session_alerts_df = pd.DataFrame(st.session_state.alerts)
        if len(alerts_df) > 0:
            alerts_df = pd.concat([alerts_df, session_alerts_df], ignore_index=True)
        else:
            alerts_df = session_alerts_df
    
    if len(alerts_df) == 0:
        st.success("✅ No active alerts!")
        return
    
    # Alert summary
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Alerts", len(alerts_df))
    with col2:
        st.metric("By Type", alerts_df['eval_type'].nunique() if 'eval_type' in alerts_df.columns else 0)
    with col3:
        avg_score = alerts_df['score'].mean() if 'score' in alerts_df.columns else 0
        st.metric("Average Score", f"{avg_score:.2f}")
    
    # Alert timeline
    if 'timestamp' in alerts_df.columns:
        alerts_df['timestamp'] = pd.to_datetime(alerts_df['timestamp'])
        fig = px.bar(
            alerts_df.groupby(alerts_df['timestamp'].dt.date).size().reset_index(name='count'),
            x='timestamp',
            y='count',
            title='Alert Frequency Over Time'
        )
        st.plotly_chart(fig, use_container_width=True)
    
    # Alert details
    st.subheader("Alert Details")
    display_cols = ['timestamp', 'eval_type', 'score', 'reasoning'] if 'reasoning' in alerts_df.columns else ['timestamp', 'eval_type', 'score']
    st.dataframe(alerts_df[display_cols], use_container_width=True)
    
    # Clear alerts button
    if st.button("🗑️ Clear All Alerts", type="secondary"):
        st.session_state.alerts = []
        st.success("Alerts cleared!")
        st.rerun()


if __name__ == "__main__":
    main()
