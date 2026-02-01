"""
Evaluation results logging system.
Stores evaluation runs with timestamps and IDs for performance tracking.
"""

import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
import hashlib


@dataclass
class EvaluationConfig:
    """Configuration used for an evaluation run."""
    llm_provider: str
    llm_model: str
    retrieval_alpha: float
    retrieval_top_k: int
    enable_reranking: bool
    temperature: float
    prompt_version: str  # e.g., "v1_original", "v2_direct"
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
    
    def get_config_id(self) -> str:
        """Generate unique ID for this configuration."""
        config_str = f"{self.llm_model}_{self.retrieval_alpha}_{self.retrieval_top_k}_{self.enable_reranking}_{self.prompt_version}"
        return hashlib.md5(config_str.encode()).hexdigest()[:8]


@dataclass
class QuestionResult:
    """Result for a single question."""
    question: str
    category: str
    answer: str
    confidence: float
    citations_count: int
    retrieval_time_ms: float
    generation_time_ms: float
    answer_length: int
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class EvaluationRun:
    """Complete evaluation run with all results."""
    run_id: str
    timestamp: str
    config: EvaluationConfig
    total_questions: int
    high_confidence_count: int  # confidence >= 0.5
    low_confidence_count: int   # confidence < 0.5
    avg_confidence: float
    avg_retrieval_time_ms: float
    avg_generation_time_ms: float
    category_scores: Dict[str, Dict[str, Any]]
    question_results: List[QuestionResult]
    notes: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "run_id": self.run_id,
            "timestamp": self.timestamp,
            "config": self.config.to_dict(),
            "summary": {
                "total_questions": self.total_questions,
                "high_confidence_count": self.high_confidence_count,
                "low_confidence_count": self.low_confidence_count,
                "success_rate": f"{(self.high_confidence_count/self.total_questions*100):.1f}%",
                "avg_confidence": round(self.avg_confidence, 3),
                "avg_retrieval_time_ms": round(self.avg_retrieval_time_ms, 1),
                "avg_generation_time_ms": round(self.avg_generation_time_ms, 1)
            },
            "category_scores": self.category_scores,
            "question_results": [q.to_dict() for q in self.question_results],
            "notes": self.notes
        }


class ResultsLogger:
    """Manages saving and loading evaluation results."""
    
    def __init__(self, results_dir: str = "evaluation_results"):
        """
        Initialize results logger.
        
        Args:
            results_dir: Directory to store results (relative to project root)
        """
        self.results_dir = Path(results_dir)
        self.results_dir.mkdir(exist_ok=True)
        self.history_file = self.results_dir / "evaluation_history.json"
    
    def generate_run_id(self, config: EvaluationConfig) -> str:
        """Generate unique run ID based on timestamp and config."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        config_id = config.get_config_id()
        return f"run_{timestamp}_{config_id}"
    
    def save_run(self, evaluation_run: EvaluationRun) -> Path:
        """
        Save evaluation run to disk.
        
        Args:
            evaluation_run: Evaluation run to save
            
        Returns:
            Path to saved file
        """
        # Save individual run file
        run_file = self.results_dir / f"{evaluation_run.run_id}.json"
        with open(run_file, 'w', encoding='utf-8') as f:
            json.dump(evaluation_run.to_dict(), f, indent=2, ensure_ascii=False)
        
        # Update history file
        self._update_history(evaluation_run)
        
        return run_file
    
    def _update_history(self, evaluation_run: EvaluationRun):
        """Update history file with run summary."""
        # Load existing history
        if self.history_file.exists():
            with open(self.history_file, 'r', encoding='utf-8') as f:
                history = json.load(f)
        else:
            history = {"runs": []}
        
        # Add new run summary
        run_summary = {
            "run_id": evaluation_run.run_id,
            "timestamp": evaluation_run.timestamp,
            "config": evaluation_run.config.to_dict(),
            "success_rate": f"{(evaluation_run.high_confidence_count/evaluation_run.total_questions*100):.1f}%",
            "avg_confidence": round(evaluation_run.avg_confidence, 3),
            "notes": evaluation_run.notes
        }
        
        history["runs"].append(run_summary)
        
        # Save updated history
        with open(self.history_file, 'w', encoding='utf-8') as f:
            json.dump(history, f, indent=2, ensure_ascii=False)
    
    def load_run(self, run_id: str) -> Optional[Dict[str, Any]]:
        """Load a specific evaluation run."""
        run_file = self.results_dir / f"{run_id}.json"
        if not run_file.exists():
            return None
        
        with open(run_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def get_history(self) -> List[Dict[str, Any]]:
        """Get all evaluation runs history."""
        if not self.history_file.exists():
            return []
        
        with open(self.history_file, 'r', encoding='utf-8') as f:
            history = json.load(f)
            return history.get("runs", [])
    
    def compare_runs(self, run_id_1: str, run_id_2: str) -> Dict[str, Any]:
        """
        Compare two evaluation runs.
        
        Args:
            run_id_1: First run ID
            run_id_2: Second run ID
            
        Returns:
            Comparison dict with improvements/regressions
        """
        run1 = self.load_run(run_id_1)
        run2 = self.load_run(run_id_2)
        
        if not run1 or not run2:
            return {"error": "One or both runs not found"}
        
        s1 = run1["summary"]
        s2 = run2["summary"]
        
        # Calculate improvements
        confidence_delta = s2["avg_confidence"] - s1["avg_confidence"]
        success_rate_1 = float(s1["success_rate"].rstrip('%'))
        success_rate_2 = float(s2["success_rate"].rstrip('%'))
        success_delta = success_rate_2 - success_rate_1
        
        return {
            "run_1": {
                "id": run_id_1,
                "timestamp": run1["timestamp"],
                "config": run1["config"]["prompt_version"],
                "success_rate": s1["success_rate"],
                "avg_confidence": s1["avg_confidence"]
            },
            "run_2": {
                "id": run_id_2,
                "timestamp": run2["timestamp"],
                "config": run2["config"]["prompt_version"],
                "success_rate": s2["success_rate"],
                "avg_confidence": s2["avg_confidence"]
            },
            "improvements": {
                "confidence_change": f"{confidence_delta:+.3f}",
                "success_rate_change": f"{success_delta:+.1f}%",
                "is_improvement": confidence_delta > 0 and success_delta > 0
            }
        }
    
    def get_latest_run(self) -> Optional[Dict[str, Any]]:
        """Get the most recent evaluation run."""
        history = self.get_history()
        if not history:
            return None
        
        latest = history[-1]
        return self.load_run(latest["run_id"])
    
    def print_summary(self, run_id: str):
        """Print formatted summary of a run."""
        run = self.load_run(run_id)
        if not run:
            print(f"Run {run_id} not found")
            return
        
        print(f"\n{'='*80}")
        print(f"EVALUATION RUN: {run['run_id']}")
        print(f"{'='*80}")
        print(f"Timestamp: {run['timestamp']}")
        print(f"Prompt Version: {run['config']['prompt_version']}")
        print(f"Model: {run['config']['llm_model']}")
        print(f"\nCONFIGURATION:")
        print(f"  Alpha: {run['config']['retrieval_alpha']}")
        print(f"  Top-K: {run['config']['retrieval_top_k']}")
        print(f"  Reranking: {run['config']['enable_reranking']}")
        print(f"  Temperature: {run['config']['temperature']}")
        print(f"\nRESULTS:")
        print(f"  Success Rate: {run['summary']['success_rate']}")
        print(f"  Avg Confidence: {run['summary']['avg_confidence']}")
        print(f"  High Confidence: {run['summary']['high_confidence_count']}/{run['summary']['total_questions']}")
        print(f"\nCATEGORY PERFORMANCE:")
        for cat, scores in run['category_scores'].items():
            print(f"  {cat}: {scores['avg_confidence']:.3f}")
        if run.get('notes'):
            print(f"\nNOTES: {run['notes']}")
        print(f"{'='*80}\n")
