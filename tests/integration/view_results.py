"""
View and compare evaluation results.
"""

import sys
from pathlib import Path
import json
from tabulate import tabulate

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.evaluation.results_logger import ResultsLogger


def view_history():
    """Display evaluation history."""
    logger = ResultsLogger()
    history = logger.get_history()
    
    if not history:
        print("No evaluation runs found.")
        return
    
    print("\n" + "="*100)
    print("EVALUATION HISTORY")
    print("="*100 + "\n")
    
    # Prepare table data
    headers = ["#", "Run ID", "Timestamp", "Prompt Version", "Success Rate", "Avg Confidence", "Notes"]
    rows = []
    
    for i, run in enumerate(history, 1):
        rows.append([
            i,
            run['run_id'][-12:],  # Last 12 chars
            run['timestamp'].split('T')[0] + ' ' + run['timestamp'].split('T')[1][:8],
            run['config']['prompt_version'],
            run['success_rate'],
            run['avg_confidence'],
            run.get('notes', '')[:30]
        ])
    
    print(tabulate(rows, headers=headers, tablefmt='grid'))
    print(f"\nTotal runs: {len(history)}")


def view_run(run_id: str = None):
    """Display detailed results for a specific run."""
    logger = ResultsLogger()
    
    if not run_id:
        # Get latest
        run = logger.get_latest_run()
        if not run:
            print("No runs found.")
            return
    else:
        run = logger.load_run(run_id)
        if not run:
            print(f"Run {run_id} not found.")
            return
    
    print("\n" + "="*100)
    print(f"EVALUATION RUN: {run['run_id']}")
    print("="*100)
    
    print(f"\n📅 Timestamp: {run['timestamp']}")
    print(f"📝 Prompt Version: {run['config']['prompt_version']}")
    print(f"🤖 Model: {run['config']['llm_model']}")
    
    print(f"\n⚙️  CONFIGURATION:")
    print(f"   Alpha: {run['config']['retrieval_alpha']}")
    print(f"   Top-K: {run['config']['retrieval_top_k']}")
    print(f"   Reranking: {run['config']['enable_reranking']}")
    print(f"   Temperature: {run['config']['temperature']}")
    
    s = run['summary']
    print(f"\n📊 RESULTS:")
    print(f"   Success Rate: {s['success_rate']}")
    print(f"   Average Confidence: {s['avg_confidence']}")
    print(f"   High Confidence: {s['high_confidence_count']}/{s['total_questions']}")
    print(f"   Low Confidence: {s['low_confidence_count']}/{s['total_questions']}")
    print(f"   Avg Retrieval Time: {s['avg_retrieval_time_ms']:.0f}ms")
    print(f"   Avg Generation Time: {s['avg_generation_time_ms']/1000:.1f}s")
    
    print(f"\n📂 CATEGORY PERFORMANCE:")
    cat_headers = ["Category", "Avg Confidence", "Questions"]
    cat_rows = []
    for cat, scores in run['category_scores'].items():
        cat_rows.append([
            cat,
            f"{scores['avg_confidence']:.3f}",
            scores['questions']
        ])
    print(tabulate(cat_rows, headers=cat_headers, tablefmt='simple'))
    
    if run.get('notes'):
        print(f"\n💬 NOTES: {run['notes']}")
    
    # Show question-level details
    print(f"\n📋 QUESTION-LEVEL RESULTS:")
    q_headers = ["#", "Category", "Question", "Confidence", "Citations", "Answer Length"]
    q_rows = []
    
    for i, qr in enumerate(run['question_results'], 1):
        confidence_icon = "✅" if qr['confidence'] >= 0.5 else "⚠️"
        q_rows.append([
            i,
            qr['category'][:20],
            qr['question'][:50] + "..." if len(qr['question']) > 50 else qr['question'],
            f"{confidence_icon} {qr['confidence']:.3f}",
            qr['citations_count'],
            qr['answer_length']
        ])
    
    print(tabulate(q_rows, headers=q_headers, tablefmt='grid'))
    print("="*100 + "\n")


def compare_runs(run_id_1: str = None, run_id_2: str = None):
    """Compare two evaluation runs."""
    logger = ResultsLogger()
    history = logger.get_history()
    
    if not history:
        print("No runs to compare.")
        return
    
    # Default: compare last two runs
    if not run_id_1 and len(history) >= 2:
        run_id_1 = history[-2]['run_id']
        run_id_2 = history[-1]['run_id']
    elif not run_id_1 or not run_id_2:
        print("Please provide two run IDs to compare.")
        return
    
    comparison = logger.compare_runs(run_id_1, run_id_2)
    
    if 'error' in comparison:
        print(f"Error: {comparison['error']}")
        return
    
    print("\n" + "="*100)
    print("COMPARISON")
    print("="*100 + "\n")
    
    # Side-by-side comparison
    headers = ["Metric", "Run 1", "Run 2", "Change"]
    rows = [
        ["Run ID", comparison['run_1']['id'][-12:], comparison['run_2']['id'][-12:], ""],
        ["Timestamp", comparison['run_1']['timestamp'].split('T')[0], comparison['run_2']['timestamp'].split('T')[0], ""],
        ["Prompt Version", comparison['run_1']['config'], comparison['run_2']['config'], ""],
        ["Success Rate", comparison['run_1']['success_rate'], comparison['run_2']['success_rate'], comparison['improvements']['success_rate_change']],
        ["Avg Confidence", comparison['run_1']['avg_confidence'], comparison['run_2']['avg_confidence'], comparison['improvements']['confidence_change']]
    ]
    
    print(tabulate(rows, headers=headers, tablefmt='grid'))
    
    if comparison['improvements']['is_improvement']:
        print("\n✅ RUN 2 SHOWS IMPROVEMENT")
    else:
        print("\n⚠️  RUN 2 SHOWS NO IMPROVEMENT OR REGRESSION")
    
    print("="*100 + "\n")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='View and compare evaluation results')
    parser.add_argument('command', choices=['history', 'view', 'compare'], help='Command to execute')
    parser.add_argument('--run-id', help='Run ID to view (optional, defaults to latest)')
    parser.add_argument('--run-id-1', help='First run ID for comparison')
    parser.add_argument('--run-id-2', help='Second run ID for comparison')
    
    args = parser.parse_args()
    
    if args.command == 'history':
        view_history()
    elif args.command == 'view':
        view_run(args.run_id)
    elif args.command == 'compare':
        compare_runs(args.run_id_1, args.run_id_2)
