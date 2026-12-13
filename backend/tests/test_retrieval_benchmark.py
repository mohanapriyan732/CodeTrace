from benchmarks.retrieval_benchmark import run_benchmark


def test_retrieval_benchmark_regression():
    result = run_benchmark(top_k=3)
    summary = result["summary"]

    assert summary["documents"] == 5
    assert summary["questions"] >= 15
    assert summary["recall_at_k"] >= 0.8
    assert summary["mrr"] >= 0.7
    assert summary["exact_quote_verification_rate"] >= 0.8
    assert summary["unsupported_refusal_rate"] >= 0.8
