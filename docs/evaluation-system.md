# Evaluation System Documentation

## Overview
The RAG system now includes comprehensive evaluation tracking with timestamped results and performance comparison.

## Files Created

### 1. **src/evaluation/results_logger.py**
   - `ResultsLogger`: Main class for saving/loading evaluation results
   - `EvaluationRun`: Complete run data with all metrics
   - `EvaluationConfig`: Configuration snapshot (model, alpha, top_k, prompt version)
   - `QuestionResult`: Individual question-level results

### 2. **tests/integration/view_results.py**
   - View evaluation history
   - Display detailed run results
   - Compare two runs side-by-side

### 3. **evaluation_results/** directory
   - Stores JSON files for each evaluation run
   - `evaluation_history.json`: Summary of all runs

## Usage

### Running an Evaluation

```bash
# Run with default settings
python tests/integration/test_robust_evaluation.py

# Run with custom version and notes
python tests/integration/test_robust_evaluation.py --version "v2_direct_prompt" --notes "Testing new prompt style"
```

### Viewing Results

```bash
# View history of all runs
python tests/integration/view_results.py history

# View latest run details
python tests/integration/view_results.py view

# View specific run
python tests/integration/view_results.py view --run-id run_20260129_123456_abc12345

# Compare last two runs
python tests/integration/view_results.py compare

# Compare specific runs
python tests/integration/view_results.py compare --run-id-1 run_xxx --run-id-2 run_yyy
```

## Evaluation Metrics Tracked

### Run-Level Metrics
- **Run ID**: Unique identifier (timestamp + config hash)
- **Timestamp**: ISO format datetime
- **Configuration**: Model, alpha, top_k, reranking, temperature, prompt version
- **Success Rate**: % of questions with confidence ≥ 0.5
- **Average Confidence**: Mean confidence across all questions
- **Timing**: Average retrieval and generation times

### Category-Level Metrics
- Average confidence per category
- Number of questions per category

### Question-Level Metrics
- Full question text
- Full answer text
- Confidence score
- Citations count
- Retrieval time
- Generation time
- Answer length

## Prompt Versions

### v1_original (Baseline)
- Used hedging language: "Based on the provided documents..."
- Encouraged acknowledgment of limitations
- **Results**: 29% success rate, 0.48 avg confidence

### v2_direct_prompt (Current)
- Direct, confident answers
- Minimal hedging language
- Natural citations integration
- **Expected**: 40-45% success rate, >0.55 avg confidence

## Comparison Workflow

1. **Baseline Run**: Establish starting point
   ```bash
   python test_robust_evaluation.py --version "v1_baseline" --notes "Initial baseline"
   ```

2. **Make Changes**: Modify prompts, parameters, or model

3. **New Run**: Test changes
   ```bash
   python test_robust_evaluation.py --version "v2_experiment" --notes "Testing X change"
   ```

4. **Compare**: Automatic comparison shown at end of run, or:
   ```bash
   python view_results.py compare
   ```

## File Structure

```
evaluation_results/
├── evaluation_history.json          # Summary of all runs
├── run_20260129_140523_abc123.json  # Individual run files
├── run_20260129_151045_def456.json
└── ...
```

## Result File Format

```json
{
  "run_id": "run_20260129_140523_abc123",
  "timestamp": "2026-01-29T14:05:23",
  "config": {
    "llm_model": "llama3.1:8b",
    "prompt_version": "v2_direct_prompt",
    ...
  },
  "summary": {
    "success_rate": "43%",
    "avg_confidence": 0.567,
    ...
  },
  "category_scores": {...},
  "question_results": [...]
}
```

## Best Practices

1. **Version Naming**: Use semantic versions (v1, v2, v2.1) with descriptive suffixes
2. **Notes**: Always add context about what changed
3. **Baseline First**: Run baseline before making changes
4. **Incremental Changes**: Change one thing at a time for clear attribution
5. **Document**: Add notes about why changes were made

## Current Experiment

**Hypothesis**: Direct prompts reduce hedging and improve confidence scores

**Baseline (v1_original)**:
- Success Rate: 29%
- Avg Confidence: 0.48
- Issue: Overly cautious language

**Test (v2_direct_prompt)**:
- Running now...
- Expected: 40-45% success rate
- Changes: Removed hedging instructions, added directness examples
