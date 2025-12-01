# Production-Ready LLM-as-Judge Monitoring System

## Overview

This is a comprehensive, production-ready Streamlit application for real-time LLM-as-judge evaluation and monitoring of AI agents. It provides an end-to-end solution for:

- **Real-time Evaluation**: Run LLM-as-judge evaluations directly from the UI
- **Database Integration**: Connect to Snowflake, PostgreSQL, CSV files, or REST APIs
- **Monitoring Dashboard**: Visualize evaluation results, trends, and alerts
- **Alert Management**: Configure thresholds and receive real-time alerts
- **Configuration Management**: Manage all settings through the UI

## Features

### 🏠 Dashboard
- Real-time metrics (average score, total evaluations, alerts, alert rate)
- Interactive charts (score trends, score distribution)
- Recent evaluations table
- Automatic data loading from connected databases

### 🔌 Database Connection
- **Snowflake**: Full configuration UI with connection testing
- **PostgreSQL**: Traditional SQL database support
- **CSV**: Local file support for testing
- **REST API**: HTTP API integration
- Connection testing and validation

### ⚖️ Real-Time Evaluation
- Direct LLM-as-judge evaluation from UI
- Multiple evaluation types (completion_score, prompt_adherence, answer_relevance)
- Real-time results with scores and reasoning
- Automatic alert generation
- Evaluation history tracking

### 📊 Evaluation History
- Complete evaluation history with filters
- Date range filtering
- Score-based filtering
- Interactive charts
- CSV export functionality

### ⚙️ Configuration
- Groq API key management
- Model selection (llama-3.3-70b-versatile, llama-3.1-70b-versatile, mixtral-8x7b-32768)
- Alert threshold configuration
- Configuration export/import (JSON)

### 🚨 Alerts
- Real-time alert monitoring
- Alert frequency visualization
- Alert details table
- Alert management (clear, filter)

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Up Environment Variables (Optional)

Create a `.env` file:

```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile

# Optional: Database configurations
SNOWFLAKE_ACCOUNT=your_account
SNOWFLAKE_USER=your_user
SNOWFLAKE_PASSWORD=your_password
SNOWFLAKE_WAREHOUSE=your_warehouse
SNOWFLAKE_DATABASE=your_database
SNOWFLAKE_SCHEMA=your_schema

POSTGRES_HOST=localhost
POSTGRES_DATABASE=your_database
POSTGRES_USER=your_user
POSTGRES_PASSWORD=your_password
POSTGRES_PORT=5432

API_URL=https://your-api.com/evaluations
API_TOKEN=your_api_token
```

### 3. Run the Application

```bash
streamlit run streamlit_app/monitoring_app.py
```

The app will open in your browser at `http://localhost:8501`

## Usage Guide

### Initial Setup

1. **Configure Groq API Key**:
   - Go to "⚙️ Configuration" page
   - Enter your Groq API key (get it from https://console.groq.com/)
   - Select your preferred model
   - Click "Save Groq Configuration"

2. **Set Alert Thresholds**:
   - In Configuration page, adjust sliders for each evaluation type
   - Default threshold is 3.0 for all types
   - Click "Save Alert Thresholds"

### Running Evaluations

1. **Navigate to "⚖️ Real-Time Evaluation"**
2. **Enter Input**:
   - Task/Prompt: The original prompt given to the agent
   - Agent Output: The JSON or text output from the agent
3. **Select Evaluation Types**:
   - Choose which evaluation types to run (completion_score, prompt_adherence, answer_relevance)
4. **Click "🚀 Run Evaluation"**
5. **View Results**:
   - Scores (1-5 scale)
   - Reasoning explanations
   - Alert status
   - Full evaluation history

### Connecting to Databases

1. **Navigate to "🔌 Database Connection"**
2. **Select Database Type** (Snowflake, PostgreSQL, CSV, or API)
3. **Enter Connection Details**:
   - For Snowflake: Account, User, Password, Warehouse, Database, Schema
   - For PostgreSQL: Host, Database, User, Password, Port
   - For CSV: File path
   - For API: URL and Token
4. **Click "Test Connection"**
5. **Once connected**, the Dashboard will automatically load data from your database

### Monitoring

1. **View Dashboard**:
   - Real-time metrics
   - Score trends over time
   - Score distributions
   - Recent evaluations

2. **Check Alerts**:
   - Navigate to "🚨 Alerts" page
   - View all alerts below threshold
   - See alert frequency charts
   - Clear alerts as needed

3. **Review History**:
   - Go to "📊 Evaluation History"
   - Filter by type, date range, or score
   - Export to CSV for analysis

## Architecture

```
┌─────────────────────────────────────────┐
│      Streamlit Monitoring App          │
├─────────────────────────────────────────┤
│  • Dashboard                            │
│  • Database Connection UI               │
│  • Real-Time Evaluation                 │
│  • Evaluation History                  │
│  • Configuration Management            │
│  • Alert Management                     │
└─────────────────────────────────────────┘
           │                    │
           ▼                    ▼
    ┌──────────┐         ┌──────────────┐
    │  Groq    │         │  Databases   │
    │  LLM API │         │  (Snowflake, │
    │          │         │   Postgres,  │
    │          │         │   CSV, API)  │
    └──────────┘         └──────────────┘
```

## Production Considerations

### Security
- **API Keys**: Store securely, never commit to version control
- **Database Credentials**: Use environment variables or secret management
- **Authentication**: Add Streamlit authentication for production
- **HTTPS**: Use HTTPS in production

### Performance
- **Caching**: Streamlit automatically caches data loading functions
- **Database Connection Pooling**: Implement for high-traffic scenarios
- **Rate Limiting**: Consider rate limits for Groq API calls
- **Async Operations**: For large-scale evaluations, consider async processing

### Scalability
- **Background Jobs**: Move heavy evaluations to background workers
- **Message Queue**: Use Redis/RabbitMQ for evaluation jobs
- **Database Optimization**: Index evaluation tables properly
- **Load Balancing**: Deploy multiple Streamlit instances behind a load balancer

### Monitoring
- **Application Logs**: Log all evaluations and errors
- **Metrics**: Track evaluation counts, API usage, errors
- **Alerting**: Set up alerts for system failures
- **Health Checks**: Implement health check endpoints

## Troubleshooting

### Groq API Errors
- **Invalid API Key**: Check your API key in Configuration
- **Rate Limits**: Groq has rate limits; wait and retry
- **Model Unavailable**: Try a different model

### Database Connection Issues
- **Connection Timeout**: Check network connectivity
- **Authentication Failed**: Verify credentials
- **Table Not Found**: Ensure evaluation_results table exists

### Evaluation Failures
- **JSON Parse Errors**: Ensure agent output is valid JSON
- **Template Errors**: Check evaluation templates
- **Timeout**: Large prompts may timeout; reduce prompt size

## Support

For issues or questions:
1. Check the main article for detailed explanations
2. Review the code repository
3. Check Groq documentation: https://console.groq.com/docs
4. Review OpenTelemetry docs: https://opentelemetry.io/docs/

## License

This project is provided as-is for educational and demonstration purposes.
