from app.trustshield.benchmark_v2 import DISCLAIMER, run_benchmark_v2


def test_confusion_matrix_sums_to_total():
    res = run_benchmark_v2(n=200, seed=42)
    cm = res["confusion_matrix"]
    assert cm["TP"] + cm["FP"] + cm["TN"] + cm["FN"] == res["total_cases"]
    assert res["total_cases"] == 200
    assert res["n_scam"] == 10
    assert res["n_legit"] == 190
    assert res["disclaimer"] == DISCLAIMER


def test_separate_warn_and_hold_metrics_in_bounds():
    res = run_benchmark_v2(n=200, seed=42)
    for tier in ("warn", "hold"):
        assert tier in res
        for metric in ("recall", "fpr"):
            val = res[tier][metric]
            assert isinstance(val, float)
            assert 0.0 <= val <= 1.0


def test_benchmark_deterministic_with_fixed_seed():
    r1 = run_benchmark_v2(n=200, seed=123)
    r2 = run_benchmark_v2(n=200, seed=123)
    assert r1 == r2
