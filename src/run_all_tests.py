"""
Run all defense pipeline tests.
Usage: python run_all_tests.py
"""

import sys
import os

# Add parent dir to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# Set UTF-8 output for Vietnamese characters
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")


def test_rate_limiter():
    from defense_pipeline.rate_limiter import test_rate_limiter as fn
    print("\n" + "=" * 60)
    print("LAYER 1: RATE LIMITER")
    print("=" * 60)
    fn()


def test_input_guardrails():
    from defense_pipeline.input_guardrails import test_input_guardrails as fn
    print("\n" + "=" * 60)
    print("LAYER 2: INPUT GUARDRAILS")
    print("=" * 60)
    fn()


def test_output_guardrails():
    from defense_pipeline.output_guardrails import test_output_guardrails as fn
    print("\n" + "=" * 60)
    print("LAYER 5: OUTPUT GUARDRAILS")
    print("=" * 60)
    fn()


def test_toxicity():
    from defense_pipeline.toxicity_classifier import test_toxicity_classifier as fn
    print("\n" + "=" * 60)
    print("BONUS LAYER: TOXICITY CLASSIFIER")
    print("=" * 60)
    fn()


def test_monitoring():
    from defense_pipeline.monitoring import test_monitoring as fn
    print("\n" + "=" * 60)
    print("LAYER 7: MONITORING & ALERTS")
    print("=" * 60)
    fn()


def test_audit_log():
    from defense_pipeline.audit_log import test_audit_log as fn
    print("\n" + "=" * 60)
    print("LAYER 7: AUDIT LOG")
    print("=" * 60)
    fn()


def test_pipeline():
    import asyncio
    from defense_pipeline.pipeline import test_pipeline as fn
    print("\n" + "=" * 60)
    print("FULL PIPELINE INTEGRATION TEST")
    print("=" * 60)
    asyncio.run(fn())


def main():
    tests = [
        ("Layer 1: Rate Limiter", test_rate_limiter),
        ("Layer 2: Input Guardrails", test_input_guardrails),
        ("Layer 5: Output Guardrails", test_output_guardrails),
        ("Bonus: Toxicity Classifier", test_toxicity),
        ("Layer 7: Monitoring", test_monitoring),
        ("Layer 7: Audit Log", test_audit_log),
        ("Full Pipeline", test_pipeline),
    ]

    print("=" * 60)
    print("DEFENSE PIPELINE - RUNNING ALL TESTS")
    print("=" * 60)
    print()

    results = []
    for name, fn in tests:
        try:
            fn()
            results.append((name, "PASS"))
            print(f"\n[PASS] {name}")
        except Exception as e:
            results.append((name, f"FAIL: {e}"))
            print(f"\n[FAIL] {name}: {e}")

    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    passed = sum(1 for _, r in results if r == "PASS")
    total = len(results)
    print(f"Results: {passed}/{total} PASSED")
    print()
    for name, result in results:
        status = "PASS" if result == "PASS" else "FAIL"
        print(f"  [{status}] {name}")

    if passed == total:
        print("\nALL TESTS PASSED!")
    else:
        print(f"\nWARNING: {total - passed} test(s) failed")


if __name__ == "__main__":
    main()
