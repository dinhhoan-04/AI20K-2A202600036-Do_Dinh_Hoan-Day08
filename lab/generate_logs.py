"""
generate_logs.py - Generate grading run logs for Sprint 4

This script is meant to be run at 17:00 when grading_questions.json becomes available.
It processes all grading questions through the RAG pipeline and logs results.

Usage:
    python generate_logs.py  # Chạy với config variant từ eval.py
"""

import json
from pathlib import Path
from datetime import datetime
from rag_answer import rag_answer

# =============================================================================
# CONFIG
# =============================================================================

GRADING_QUESTIONS_PATH = Path(__file__).parent / "data" / "grading_questions.json"
LOGS_DIR = Path(__file__).parent / "logs"

# Use BASELINE config (Dense wins against Hybrid) — từ Sprint 3 decision
GRADING_CONFIG = {
    "retrieval_mode": "dense",  # ✅ Baseline selected: 4.20/5 > Hybrid 4.08/5
    "top_k_search": 10,
    "top_k_select": 3,
    "use_rerank": False,
}


def generate_grading_logs():
    """
    Load grading_questions.json, run through pipeline, generate logs/grading_run.json
    """
    
    # Kiểm tra file grading questions có tồn tại
    if not GRADING_QUESTIONS_PATH.exists():
        print(f"❌ File không tồn tại: {GRADING_QUESTIONS_PATH}")
        print("Hãy chắc chắn file 'grading_questions.json' được public tại 17:00")
        return
    
    print("=" * 70)
    print("Generating Grading Logs")
    print("=" * 70)
    
    # Load questions
    with open(GRADING_QUESTIONS_PATH, "r", encoding="utf-8") as f:
        questions = json.load(f)
    
    print(f"\nLoaded {len(questions)} grading questions")
    print(f"Config: retrieval_mode={GRADING_CONFIG['retrieval_mode']}")
    
    # Process each question
    log_entries = []
    
    for i, q in enumerate(questions, 1):
        qid = q.get("id", f"gq{i:02d}")
        question = q.get("question", "")
        expected_answer = q.get("expected_answer", "")
        expected_sources = q.get("expected_sources", [])
        difficulty = q.get("difficulty", "medium")
        points_max = q.get("points", 10)
        
        print(f"\n[{i}/{len(questions)}] {qid} ({difficulty}): {question[:50]}...")
        
        try:
            # Run RAG pipeline
            result = rag_answer(
                query=question,
                retrieval_mode=GRADING_CONFIG["retrieval_mode"],
                top_k_search=GRADING_CONFIG["top_k_search"],
                top_k_select=GRADING_CONFIG["top_k_select"],
                use_rerank=GRADING_CONFIG["use_rerank"],
                verbose=False,
            )
            
            answer = result["answer"]
            sources = result["sources"]
            chunks_used = result["chunks_used"]
            
            # Extract retrieved sources from chunks
            retrieved_sources = set()
            for chunk in chunks_used:
                if "source" in chunk:
                    retrieved_sources.add(chunk["source"])
            
            # Calculate evaluation metrics
            # TODO: Implement proper scoring; for now, manual assessment required
            source_recall = len(retrieved_sources & set(expected_sources)) / len(expected_sources) if expected_sources else 1.0
            
            # Create log entry
            entry = {
                "id": qid,
                "question": question,
                "generated_answer": answer,
                "expected_answer": expected_answer,
                "sources_retrieved": list(sources),
                "expected_sources": expected_sources,
                "chunks_retrieved": len(chunks_used),
                "source_recall": round(source_recall, 2),
                "difficulty": difficulty,
                "points_max": points_max,
                "retrieval_mode": GRADING_CONFIG["retrieval_mode"],
                "timestamp": datetime.now().isoformat(),
                "notes": "Manual evaluation required for faithfulness, relevance, completeness scoring",
            }
            
            log_entries.append(entry)
            
            print(f"  ✓ Answer: {answer[:60]}...")
            print(f"  ✓ Sources: {sources}")
            print(f"  ✓ Source Recall: {source_recall:.2%}")
            
        except Exception as e:
            print(f"  ❌ Error: {e}")
            
            # Still log the error
            entry = {
                "id": qid,
                "question": question,
                "generated_answer": f"ERROR: {str(e)}",
                "expected_answer": expected_answer,
                "sources_retrieved": [],
                "expected_sources": expected_sources,
                "chunks_retrieved": 0,
                "source_recall": 0.0,
                "difficulty": difficulty,
                "points_max": points_max,
                "retrieval_mode": GRADING_CONFIG["retrieval_mode"],
                "timestamp": datetime.now().isoformat(),
                "error": str(e),
            }
            log_entries.append(entry)
    
    # Save logs
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    log_path = LOGS_DIR / "grading_run.json"
    
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(log_entries, f, ensure_ascii=False, indent=2)
    
    # Calculate summary stats
    total_source_recall = sum(e.get("source_recall", 0) for e in log_entries if e.get("source_recall") is not None)
    avg_source_recall = total_source_recall / len([e for e in log_entries if e.get("source_recall") is not None]) if log_entries else 0
    
    print(f"\n{'='*70}")
    print(f"✓ Grading logs saved to: {log_path}")
    print(f"✓ Processed {len(log_entries)} questions")
    print(f"✓ Average Source Recall: {avg_source_recall:.2%}")
    print(f"✓ Config: {GRADING_CONFIG['retrieval_mode']} retrieval (Baseline selected)")
    print(f"✓ Timestamp: {datetime.now().isoformat()}")
    print('='*70)
    print("\n📋 Next Steps:")
    print("   1. Manually score: faithfulness, relevance, completeness for each Q")
    print("   2. Add scores to logs/grading_run.json")
    print("   3. Generate report: generate_grading_report.py")
    print('='*70)


if __name__ == "__main__":
    # Note: This script will wait for grading_questions.json to be available
    # In actual lab, this runs at 17:00 when the file is published
    
    import sys
    
    # Check if grading_questions.json exists before proceeding
    if not GRADING_QUESTIONS_PATH.exists():
        print("\n⏳ Waiting for grading_questions.json...")
        print(f"Expected path: {GRADING_QUESTIONS_PATH}")
        print("\nThis script should be run after 17:00 when grading_questions.json is published.")
        
        # In lab setting, user would: 
        # 1. Copy grading_questions.json to data/
        # 2. Run this script
        
        # For demo, let's create a sample grading_questions.json if it doesn't exist
        print("\n📝 Creating sample grading_questions.json for testing...")
        sample_questions = [
            {
                "id": "gq01",
                "question": "SLA xử lý ticket P1 thay đổi gì so với phiên bản trước?"
            },
            {
                "id": "gq02",
                "question": "Remote + VPN + giới hạn thiết bị?"
            },
            {
                "id": "gq03",
                "question": "Flash Sale + đã kích hoạt → hoàn tiền không?"
            },
        ]
        
        with open(GRADING_QUESTIONS_PATH, "w", encoding="utf-8") as f:
            json.dump(sample_questions, f, ensure_ascii=False, indent=2)
        
        print(f"✓ Created sample file: {GRADING_QUESTIONS_PATH}")
    
    generate_grading_logs()
