"""
RecallAI Memory Evaluation Script

Runs automated tests against the memory system to verify:
- Memory storage
- Semantic retrieval
- Corrections / updates
- Duplicate prevention
- Deletion
- Cross-session persistence

Usage:
    cd C:\\RecallAI-Self_Learning_Project
    python evaluation/run_evaluation.py

Requires a configured .env file with the appropriate API keys.
"""

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import load_settings, get_mem0_config  # noqa: E402
from memory_manager import MemoryManager  # noqa: E402

EVAL_FILE = Path(__file__).parent / "eval_dataset.json"
TEST_USER = "eval_test_user"
RESULTS = []


def log(status, test_id, message):
    icon = "PASS" if status else "FAIL"
    RESULTS.append({"id": test_id, "passed": status, "message": message})
    print(f"  [{icon}] {test_id}: {message}")


def run_storage_test(mm, scenario):
    mm.add_memory(scenario["messages"], user_id=TEST_USER)
    time.sleep(1)
    results = mm.search_memories(scenario["search_query"], user_id=TEST_USER, limit=5)
    found_texts = " ".join(
        m.get("memory", "") for m in results
    ).lower()

    all_found = True
    for expected in scenario["expected_memories"]:
        if expected.lower() not in found_texts:
            all_found = False
            break

    log(all_found, scenario["id"], f"Found: {found_texts[:120]}")


def run_retrieval_test(mm, scenario):
    for mem_text in scenario["setup_memories"]:
        mm.add_memory(
            [{"role": "user", "content": mem_text}], user_id=TEST_USER
        )
    time.sleep(1)

    results = mm.search_memories(scenario["search_query"], user_id=TEST_USER, limit=3)
    found_texts = " ".join(m.get("memory", "") for m in results).lower()

    relevant_found = any(
        kw.lower() in found_texts for kw in scenario["expected_relevant"]
    )
    irrelevant_absent = not any(
        kw.lower() in found_texts for kw in scenario["expected_irrelevant"]
    )

    passed = relevant_found and irrelevant_absent
    log(
        passed,
        scenario["id"],
        f"Relevant found: {relevant_found}, Irrelevant absent: {irrelevant_absent}",
    )


def run_update_test(mm, scenario):
    mm.add_memory(scenario["initial_messages"], user_id=TEST_USER)
    time.sleep(1)
    mm.add_memory(scenario["correction_messages"], user_id=TEST_USER)
    time.sleep(1)

    results = mm.search_memories(scenario["search_query"], user_id=TEST_USER, limit=5)
    found_texts = " ".join(m.get("memory", "") for m in results).lower()

    correction_applied = any(
        kw.lower() in found_texts for kw in scenario["expected_after_correction"]
    )
    log(
        correction_applied,
        scenario["id"],
        f"Correction reflected: {correction_applied} | Found: {found_texts[:120]}",
    )


def run_deduplication_test(mm, scenario):
    mm.add_memory(scenario["messages_round1"], user_id=TEST_USER)
    time.sleep(1)
    mm.add_memory(scenario["messages_round2"], user_id=TEST_USER)
    time.sleep(1)

    results = mm.search_memories(scenario["search_query"], user_id=TEST_USER, limit=10)
    count = len(results)
    max_expected = scenario["max_expected_memories"]
    passed = count <= max_expected
    log(passed, scenario["id"], f"Memory count: {count} (max expected: {max_expected})")


def run_deletion_test(mm, scenario):
    mm.add_memory(scenario["setup_message"], user_id=TEST_USER)
    time.sleep(1)

    results = mm.search_memories(scenario["search_query"], user_id=TEST_USER, limit=5)
    if not results:
        log(False, scenario["id"], "No memory was stored to delete.")
        return

    mem_id = results[0].get("id")
    deleted = mm.delete_memory(mem_id)

    results_after = mm.search_memories(
        scenario["search_query"], user_id=TEST_USER, limit=5
    )
    still_present = any(
        m.get("id") == mem_id for m in results_after
    )

    passed = deleted and not still_present
    log(passed, scenario["id"], f"Deleted: {deleted}, Still present: {still_present}")


def run_persistence_test(mm, scenario):
    mm.add_memory(scenario["messages"], user_id=TEST_USER)
    time.sleep(1)

    settings = load_settings()
    # Local Qdrant allows one client per folder, so close it before reopening
    mm.memory.vector_store.client.close()
    mm2 = MemoryManager(get_mem0_config(settings))
    if not mm2.available:
        log(False, scenario["id"], "Could not create second MemoryManager instance.")
        return

    mm.memory = mm2.memory

    results = mm2.search_memories(scenario["search_query"], user_id=TEST_USER, limit=5)
    found_texts = " ".join(m.get("memory", "") for m in results).lower()

    all_found = all(
        kw.lower() in found_texts for kw in scenario["expected_memories"]
    )
    log(all_found, scenario["id"], f"Persistence check: {found_texts[:120]}")


def main():
    print("=" * 60)
    print("RecallAI Memory Evaluation")
    print("=" * 60)

    settings = load_settings()
    config = get_mem0_config(settings)
    mm = MemoryManager(config)

    if not mm.available:
        print(f"ERROR: Memory service unavailable: {getattr(mm, 'init_error', 'unknown')}")
        sys.exit(1)

    with open(EVAL_FILE) as f:
        dataset = json.load(f)

    # Clean up test user data
    print(f"\nCleaning up test user '{TEST_USER}'...")
    mm.delete_all_memories(TEST_USER)
    time.sleep(1)

    print(f"\nRunning {len(dataset['test_scenarios'])} test scenarios...\n")

    dispatch = {
        "storage": run_storage_test,
        "retrieval": run_retrieval_test,
        "update": run_update_test,
        "deduplication": run_deduplication_test,
        "deletion": run_deletion_test,
        "persistence": run_persistence_test,
    }

    for scenario in dataset["test_scenarios"]:
        test_type = scenario["type"]
        handler = dispatch.get(test_type)
        if handler:
            try:
                handler(mm, scenario)
            except Exception as e:
                log(False, scenario["id"], f"Exception: {e}")
        else:
            print(f"  [SKIP] {scenario['id']}: response_quality tests require manual review")

    # Summary
    print("\n" + "=" * 60)
    passed = sum(1 for r in RESULTS if r["passed"])
    total = len(RESULTS)
    print(f"Results: {passed}/{total} passed")
    print("=" * 60)

    # Clean up
    print(f"\nCleaning up test user '{TEST_USER}'...")
    mm.delete_all_memories(TEST_USER)

    # Write results
    results_file = Path(__file__).parent / "eval_results.json"
    with open(results_file, "w") as f:
        json.dump(
            {"total": total, "passed": passed, "failed": total - passed, "details": RESULTS},
            f,
            indent=2,
        )
    print(f"Results saved to {results_file}")


if __name__ == "__main__":
    main()
