# Sample CSV File for Testing

## File Location

The sample CSV file is located at: `evaluation_results.csv` (project root)

## CSV Format

The CSV file contains the following columns:

- **timestamp**: ISO format datetime (e.g., "2025-01-01 08:15:23")
- **evaluation_type**: Type of evaluation (`completion_score`, `prompt_adherence`, `answer_relevance`)
- **score**: Evaluation score (float, 1.0-5.0)
- **trace_id**: Unique trace identifier (e.g., "trace_001")
- **prompt**: Original prompt given to the agent (optional)
- **completion**: Agent output JSON (optional)
- **reasoning**: Evaluation reasoning text (optional)

## Required Columns

The minimum required columns for the dashboard are:
- `timestamp` (or `date`)
- `evaluation_type`
- `score`
- `trace_id`

## Using the CSV

1. **In Database Connection Page**:
   - Select "CSV" as database type
   - Enter path: `evaluation_results.csv` (or full path)
   - Click "Test Connection"

2. **Automatic Detection**:
   - The app will automatically try to find `evaluation_results.csv` in:
     - Project root directory
     - `data/` subdirectory
     - `streamlit_app/` directory

## Sample Data

The CSV contains 90 evaluation records spanning 3 days (January 1-3, 2025) with:
- Various evaluation types (completion_score, prompt_adherence, answer_relevance)
- Score range from 1.4 to 4.9
- Mix of good (4.0+), acceptable (3.0-4.0), and poor (<3.0) evaluations
- Realistic patterns showing some alerts below threshold

## Creating Your Own CSV

To create your own CSV file:

```python
import pandas as pd
from datetime import datetime, timedelta

data = []
for i in range(30):  # 30 days
    date = datetime.now() - timedelta(days=i)
    data.append({
        'timestamp': date.isoformat(),
        'evaluation_type': 'completion_score',
        'score': 4.2,  # Your score
        'trace_id': f'trace_{i:03d}',
        'prompt': 'Your prompt here',
        'completion': '{"rule_type": "cross_field", ...}',
        'reasoning': 'Evaluation reasoning'
    })

df = pd.DataFrame(data)
df.to_csv('evaluation_results.csv', index=False)
```

## Notes

- The CSV uses standard comma separation
- JSON fields in `completion` column should be properly formatted
- Timestamps should be in ISO format or readable by `pd.to_datetime()`
- The app will filter data based on the "days" parameter (default: 30 days)
