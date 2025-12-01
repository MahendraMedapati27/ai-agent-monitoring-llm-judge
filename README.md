# LLM-as-Judge: Catching AI Agents Misbehaving in Production

A comprehensive guide and implementation for monitoring AI agents in production using LLM-as-judge evaluation techniques.

## 📖 Article

This repository accompanies the Medium article: **"The Day We Caught Our AI Agent Red-Handed: Building Production-Grade LLM Evaluation Systems That Actually Work"**

[Link to Medium Article - Add your article URL here]

## 🎯 Overview

This project demonstrates how to:

- Set up LLM-as-judge evaluation systems for AI agents
- Monitor agent outputs in production using OpenTelemetry
- Implement six proven evaluation strategies
- Build a complete monitoring pipeline with S3 and Snowflake
- Visualize evaluation results with Streamlit

## 🏗️ Project Structure

```
ai-agent-monitoring-llm-judge/
├── article.md                    # Full Medium article
├── code/
│   ├── evaluation_templates.py   # Evaluation prompt templates
│   ├── evaluation_engine.py      # Core evaluation engine
│   ├── score_smoothing.py        # Score smoothing utilities
│   ├── telemetry_setup.py        # OpenTelemetry configuration
│   └── agent_instrumentation.py  # Agent tracing examples
├── streamlit_app/
│   ├── app.py                    # Simple visualization dashboard
│   ├── monitoring_app.py         # Production-ready monitoring system (RECOMMENDED)
│   ├── data_connectors.py        # Database connection utilities
│   └── README_MONITORING_APP.md  # Detailed monitoring app documentation
├── images/                        # Placeholder for article images
├── requirements.txt               # Python dependencies
└── README.md                     # This file
```

## 🚀 Quick Start

### 1. Get Your Groq API Key

1. Sign up at [https://console.groq.com/](https://console.groq.com/)
2. Navigate to API Keys section
3. Create a new API key
4. Copy the key (you'll need it in the next step)

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Set Up Environment Variables

1. Copy the example environment file:
   ```bash
   # On Linux/Mac:
   cp .env.example .env
   
   # On Windows (PowerShell):
   Copy-Item .env.example .env
   
   # Or manually create .env file and copy contents from .env.example
   ```

2. Edit the `.env` file and add your Groq API key:
   ```env
   # LLM Configuration (Groq)
   GROQ_API_KEY=your_groq_api_key_here
   # Get your API key from: https://console.groq.com/
   
   # AWS Configuration (optional - for S3)
   # AWS_ACCESS_KEY_ID=your_access_key
   # AWS_SECRET_ACCESS_KEY=your_secret_key
   # AWS_REGION=us-east-1
   # S3_BUCKET=your-traces-bucket
   
   # Snowflake Configuration (optional)
   # SNOWFLAKE_ACCOUNT=your_account
   # SNOWFLAKE_USER=your_user
   # SNOWFLAKE_PASSWORD=your_password
   # SNOWFLAKE_WAREHOUSE=your_warehouse
   # SNOWFLAKE_DATABASE=your_database
   # SNOWFLAKE_SCHEMA=your_schema
   ```

### 4. Run the Streamlit Dashboard

**Option A: Production-Ready Monitoring App (Recommended)**
```bash
streamlit run streamlit_app/monitoring_app.py
```

This is a comprehensive monitoring system with:
- Real-time LLM-as-judge evaluation
- Database connection UI (Snowflake, PostgreSQL, CSV, API)
- Alert management
- Configuration management
- Evaluation history tracking

**Option B: Simple Visualization Dashboard**
```bash
streamlit run streamlit_app/app.py
```

This is a simpler dashboard for visualizing evaluation results.

### 5. Run Example Agent Instrumentation

```bash
python code/agent_instrumentation.py
```

**Note**: Make sure you have set the `GROQ_API_KEY` in your `.env` file (or as an environment variable) before running any examples. The code will automatically load variables from the `.env` file.

## 📚 Key Concepts

### Evaluation Strategies

1. **Few-Shot Prompting**: Provide examples in evaluation prompts
2. **Step Decomposition**: Break complex evaluations into steps
3. **Criteria Decomposition**: Separate evaluation dimensions
4. **Grading Rubric**: Use clear scoring scales (1-5)
5. **Structured Outputs**: Request JSON format responses
6. **Score Smoothing**: Apply moving averages to reduce noise

### Architecture

```
AI Agent → OpenTelemetry SDK → S3 Storage → Snowflake → Evaluation Engine → Alerts
```

## 🔧 Usage Examples

### Basic Evaluation

```python
from code.evaluation_engine import EvaluationEngine, GroqLLMClient

# Initialize with Groq (fast inference)
llm_client = GroqLLMClient(model_name="llama-3.3-70b-versatile")
engine = EvaluationEngine(llm_client)

# Evaluate a trace
results = engine.evaluate_trace("trace_123")
print(results)
```

### Score Smoothing

```python
from code.score_smoothing import ScoreSmoother

smoother = ScoreSmoother(window_size=5)
smoothed_score = smoother.add_score(3.2)
print(f"Smoothed score: {smoothed_score}")
```

### Agent Instrumentation

```python
from code.telemetry_setup import setup_telemetry, AgentInstrumentation
from code.agent_instrumentation import MonitoringAgent, GroqAgentClient

# Set up tracing
tracer = setup_telemetry(service_name="my-agent", console_export=True)
instrumentation = AgentInstrumentation(tracer)

# Create agent with Groq
agent = MonitoringAgent(GroqAgentClient(model_name="llama-3.3-70b-versatile"), instrumentation)

# Generate recommendation (automatically traced)
result = agent.generate_recommendation({
    "type": "cross_field_rule",
    "description": "Validate timestamp ordering"
})
```

## 📊 Evaluation Templates

The repository includes ready-to-use evaluation templates:

- **Completion Score**: Assesses if the task was fully completed
- **Prompt Adherence**: Checks if instructions were followed
- **Answer Relevance**: Evaluates response relevance to the question
- **Clarity**: Assesses response clarity and readability
- **Completeness**: Checks if all aspects were addressed

## 🎨 Streamlit Dashboard Features

- **Trend Analysis**: View evaluation scores over time
- **Score Distribution**: See score histograms
- **Alert Monitoring**: Track alert frequency
- **Interactive Evaluator**: Test evaluations in real-time
- **Strategy Examples**: Learn about evaluation techniques

## 🔍 Monitoring Best Practices

1. **Start Simple**: Begin with 2-3 core metrics
2. **Use Structured Outputs**: JSON reduces ambiguity
3. **Separate Concerns**: One evaluator per dimension
4. **Smooth Scores**: Account for evaluation noise
5. **Automate Everything**: Manual evaluation doesn't scale
6. **Monitor the Monitors**: Your evaluation system needs monitoring too

## 🐛 Common Issues

### Issue: High False Positive Rate

**Solution**: Adjust thresholds based on real incidents, not theoretical concerns. Use score smoothing and re-evaluation for borderline cases.

### Issue: Evaluation Inconsistency

**Solution**: 
- Use clear rubrics with integer scores (1-5)
- Provide few-shot examples
- Use structured JSON outputs
- Consider ensemble evaluation with multiple judges

### Issue: Slow Evaluation

**Solution**:
- Batch evaluations
- Use faster/cheaper models for initial screening
- Cache evaluation results
- Run evaluations asynchronously

## 📖 Further Reading

- **G-Eval Paper**: Liu et al., "G-Eval: NLG Evaluation using GPT-4 with Better Human Alignment", EMNLP 2023
- **OpenTelemetry Docs**: https://opentelemetry.io/docs/
- **LLM-as-Judge Survey**: Comprehensive survey on LLM-based evaluation methods

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📝 License

This project is provided as-is for educational and demonstration purposes.

## 🙏 Acknowledgments

- Monte Carlo Data for the original concept and use case
- The OpenTelemetry community
- Researchers working on LLM evaluation methodologies

## 📧 Contact

For questions or feedback, please open an issue on GitHub.

---

**Note**: This is a demonstration repository. For production use, ensure you:
- Implement proper error handling
- Add authentication and authorization
- Set up proper logging
- Configure monitoring and alerting
- Follow security best practices
- Comply with data privacy regulations
