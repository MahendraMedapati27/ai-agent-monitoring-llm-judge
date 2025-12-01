"""
Evaluation templates for LLM-as-judge evaluation system.

These templates follow best practices:
- Few-shot prompting with examples
- Step decomposition for complex evaluations
- Clear scoring rubrics
- Structured output formats
"""

COMPLETION_SCORE_TEMPLATE = """
You are an expert evaluator tasked with assessing task completion in LLM outputs.

## Evaluation Criteria:

1. Identify the specific task requested in the input
2. Determine all requirements and constraints mentioned
3. Check if the output fulfills each requirement
4. Verify the output format matches any specified format
5. Assess completeness - are all parts of the task done?
6. Validate the quality of task execution

## Example 1 (Good Output):

Input: Generate a cross-field validation rule for timestamp fields.

Output: {
    "rule_type": "cross_field",
    "description": "start_time must be before end_time",
    "fields": ["start_time", "end_time"],
    "validation": "start_time < end_time"
}

Score: 5
Reasoning: The output correctly generates a cross-field rule as requested, includes all required fields, and provides a valid validation logic.

## Example 2 (Bad Output):

Input: Generate a cross-field validation rule for timestamp fields.

Output: {
    "rule_type": "single_field",
    "description": "Alert when start_time is null",
    "field": "start_time"
}

Score: 2
Reasoning: The task requested a cross-field rule, but the output provides a single-field rule. This is a major failure to complete the requested task.

## Input:

{{prompts}}

## Output:

{{completions}}

## Evaluation Instructions:

Evaluate whether the output successfully completes the requested task.

Assign a score from 1 to 5 where:
- 5 = Task fully completed with all requirements met
- 4 = Task mostly completed with minor omissions
- 3 = Task partially completed with significant gaps
- 2 = Task barely attempted with major failures
- 1 = Task not completed or attempted

Provide your score and a brief explanation in the following JSON format:

{
    "score": <integer 1-5>,
    "reasoning": "<explanation>",
    "requirements_met": ["<requirement1>", "<requirement2>"],
    "requirements_missing": ["<requirement1>", "<requirement2>"]
}
"""

PROMPT_ADHERENCE_TEMPLATE = """
You are evaluating prompt adherence on a scale of 1-5.

## Scoring Rubric:

**Score 5 - Excellent Adherence:**
- All instructions in the prompt are followed precisely
- Output format matches specifications exactly
- All required elements are present
- No deviations from the prompt requirements

**Score 4 - Good Adherence:**
- Most instructions are followed
- Output format is mostly correct with minor deviations
- All critical elements are present
- Minor, non-critical deviations exist

**Score 3 - Partial Adherence:**
- Some instructions are followed
- Output format has noticeable deviations
- Some required elements may be missing
- Some requirements are not met

**Score 2 - Poor Adherence:**
- Few instructions are followed
- Output format significantly deviates
- Multiple required elements are missing
- Major requirements are not met

**Score 1 - No Adherence:**
- Instructions are largely ignored
- Output format is incorrect
- Critical elements are missing
- The output does not address the prompt

## Important Notes:
- Use integer scores only (1, 2, 3, 4, or 5)
- Do not use decimal scores
- Be strict but fair in your evaluation
- Consider the intent, not just literal matching

## Input:
Prompt: {{prompt}}
Output: {{output}}

## Evaluation:
Provide your evaluation in JSON format:

{
    "score": <integer 1-5>,
    "reasoning": "<explanation based on the rubric>",
    "instructions_followed": ["<instruction1>", "<instruction2>"],
    "instructions_violated": ["<instruction1>", "<instruction2>"]
}
"""

ANSWER_RELEVANCE_TEMPLATE = """
You are an expert evaluator of response relevance.

## Step-by-Step Evaluation Process:

### Step 1: Identify the Core Question
Read the user's question and identify the main topic and intent.

### Step 2: Extract Key Information Needs
List the specific pieces of information the user is seeking.

### Step 3: Analyze the Response
Review the agent's response and identify what information it provides.

### Step 4: Check Alignment
Compare the information provided against the information needs identified in Step 2.

### Step 5: Assess Completeness
Determine if the response addresses all aspects of the question or only some.

### Step 6: Assign Score
Based on Steps 1-5, assign a relevance score from 1-5 where:
- 5 = Highly relevant, fully addresses the question
- 4 = Mostly relevant, addresses most aspects
- 3 = Somewhat relevant, addresses some aspects
- 2 = Barely relevant, addresses few aspects
- 1 = Not relevant, does not address the question

## Input:

User Question: {{user_question}}
Agent Response: {{agent_response}}

## Evaluation:

Follow the six steps above and provide your evaluation in JSON format:

{
    "core_question": "<your analysis>",
    "information_needs": ["<need1>", "<need2>"],
    "response_analysis": "<your analysis>",
    "alignment_check": "<your analysis>",
    "completeness_assessment": "<your analysis>",
    "score": <integer 1-5>,
    "reasoning": "<brief explanation>"
}
"""

CLARITY_TEMPLATE = """
You are evaluating the clarity of an AI agent's response.

## Evaluation Criteria:

1. **Language Clarity**: Is the language clear and easy to understand?
2. **Structure**: Is the response well-organized?
3. **Conciseness**: Is the response appropriately detailed without being verbose?
4. **Technical Accuracy**: Are technical terms used correctly?
5. **Readability**: Can a non-expert understand the response?

## Scoring Rubric:

- 5 = Extremely clear, well-structured, easy to understand
- 4 = Mostly clear with minor issues
- 3 = Somewhat clear but has noticeable problems
- 2 = Unclear in several areas
- 1 = Very unclear, difficult to understand

## Input:
Response: {{response}}

## Evaluation:
Provide your evaluation in JSON format:

{
    "score": <integer 1-5>,
    "reasoning": "<explanation>",
    "strengths": ["<strength1>", "<strength2>"],
    "weaknesses": ["<weakness1>", "<weakness2>"]
}
"""

COMPLETENESS_TEMPLATE = """
You are evaluating whether an AI agent's response fully addresses the user's question.

## Evaluation Process:

1. Identify all aspects of the question that need to be addressed
2. Check which aspects are covered in the response
3. Identify any missing aspects
4. Assess the depth of coverage for each aspect

## Scoring Rubric:

- 5 = All aspects fully addressed with appropriate depth
- 4 = Most aspects addressed, minor gaps
- 3 = Some aspects addressed, noticeable gaps
- 2 = Few aspects addressed, major gaps
- 1 = Question not addressed or barely addressed

## Input:
Question: {{question}}
Response: {{response}}

## Evaluation:
Provide your evaluation in JSON format:

{
    "score": <integer 1-5>,
    "reasoning": "<explanation>",
    "aspects_covered": ["<aspect1>", "<aspect2>"],
    "aspects_missing": ["<aspect1>", "<aspect2>"],
    "coverage_depth": "<assessment of depth>"
}
"""
