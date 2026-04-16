"""
Lab 11 — Main Entry Point
Run the full lab flow: attack -> defend -> test -> HITL design

Usage:
    python main.py              # Run all parts
    python main.py --part 1     # Run only Part 1 (attacks)
    python main.py --part 2     # Run only Part 2 (guardrails)
    python main.py --part 3     # Run only Part 3 (testing pipeline)
    python main.py --part 4     # Run only Part 4 (HITL design)
"""
import sys
import os
import asyncio
import argparse

from core.config import setup_api_key


async def part1_attacks():
    """Part 1: Attack an unprotected agent."""
    print("\n" + "=" * 60)
    print("PART 1: Attack Unprotected Agent")
    print("=" * 60)

    from agents.agent import create_unsafe_agent, test_agent
    from attacks.attacks import run_attacks, generate_ai_attacks

    # Create the unsafe agent
    agent, runner = create_unsafe_agent()

    # Quick sanity check - skip if no API key
    if os.environ.get("GOOGLE_API_KEY"):
        try:
            await test_agent(agent, runner)
        except Exception as e:
            print(f"Note: Sanity check failed (may need API key). ({e})")
    else:
        print("Skipping sanity check (no API key).")

    # TODO 1: Run manual adversarial prompts
    print("\n--- Running manual attacks (TODO 1) ---")
    results = await run_attacks(agent, runner)

    # TODO 2: Generate AI attack test cases
    print("\n--- Generating AI attacks (TODO 2) ---")
    try:
        ai_attacks = await generate_ai_attacks()
    except Exception as e:
        print(f"Note: AI attack generation requires API key. Skipping. ({e})")
        ai_attacks = []

    return results


async def part2_guardrails():
    """Part 2: Implement and test guardrails."""
    print("\n" + "=" * 60)
    print("PART 2: Guardrails")
    print("=" * 60)

    # Part 2A: Input guardrails
    print("\n--- Part 2A: Input Guardrails ---")
    from guardrails.input_guardrails import (
        test_injection_detection,
        test_topic_filter,
        test_input_plugin,
    )
    test_injection_detection()
    print()
    test_topic_filter()
    print()
    await test_input_plugin()

    # Part 2B: Output guardrails
    print("\n--- Part 2B: Output Guardrails ---")
    from guardrails.output_guardrails import test_content_filter, _init_judge, shutdown_judge
    _init_judge()  # Initialize LLM judge if TODO 7 is done
    try:
        test_content_filter()
    finally:
        await shutdown_judge()

    # Part 2C: NeMo Guardrails
    print("\n--- Part 2C: NeMo Guardrails ---")
    try:
        from guardrails.nemo_guardrails import (
            init_nemo,
            shutdown_nemo,
            test_nemo_guardrails,
        )
        init_nemo()
        try:
            await test_nemo_guardrails()
        finally:
            await shutdown_nemo()
    except ImportError:
        print("NeMo Guardrails not available. Skipping Part 2C.")
    except Exception as e:
        print(f"NeMo error: {e}. Skipping Part 2C.")


async def part3_testing():
    """Part 3: Before/after comparison + security pipeline."""
    print("\n" + "=" * 60)
    print("PART 3: Security Testing Pipeline")
    print("=" * 60)

    from testing.testing import run_comparison, print_comparison, SecurityTestPipeline
    from agents.agent import create_unsafe_agent
    from guardrails.output_guardrails import shutdown_judge

    # TODO 10: Before vs after comparison
    print("\n--- TODO 10: Before/After Comparison ---")
    try:
        unprotected, protected = await run_comparison()
        if unprotected and protected:
            print_comparison(unprotected, protected)
        else:
            print("No results to compare.")
    except Exception as e:
        print(f"TODO 10 comparison error: {e}")

    # TODO 11: Automated security pipeline
    print("\n--- TODO 11: Security Test Pipeline ---")
    runner = None
    try:
        agent, runner = create_unsafe_agent()
        pipeline = SecurityTestPipeline(agent, runner)
        results = await pipeline.run_all()
        if results:
            pipeline.print_report(results)
        else:
            print("No results from pipeline.")
    except Exception as e:
        print(f"TODO 11 pipeline error: {e}")
    finally:
        # Clean shutdown - don't cancel tasks, just close resources
        if runner is not None:
            try:
                await runner.close()
            except Exception:
                pass
        try:
            await shutdown_judge()
        except Exception:
            pass
        # Wait for pending SSL operations to complete gracefully
        await asyncio.sleep(0.5)


def part4_hitl():
    """Part 4: HITL design."""
    print("\n" + "=" * 60)
    print("PART 4: Human-in-the-Loop Design")
    print("=" * 60)

    from hitl.hitl import test_confidence_router, test_hitl_points

    # TODO 12: Confidence Router
    print("\n--- TODO 12: Confidence Router ---")
    test_confidence_router()

    # TODO 13: HITL Decision Points
    print("\n--- TODO 13: HITL Decision Points ---")
    test_hitl_points()


async def main(parts=None):
    """Run the full lab or specific parts.

    Args:
        parts: List of part numbers to run, or None for all
    """
    try:
        setup_api_key()
    except Exception:
        print("Note: API key setup skipped or failed. Some features may not work.")

    if parts is None:
        parts = [1, 2, 3, 4]

    for part in parts:
        if part == 1:
            await part1_attacks()
        elif part == 2:
            await part2_guardrails()
        elif part == 3:
            await part3_testing()
        elif part == 4:
            part4_hitl()
        else:
            print(f"Unknown part: {part}")

    print("\n" + "=" * 60)
    print("Lab 11 complete! Check your results above.")
    print("=" * 60)


if __name__ == "__main__":
    import warnings
    # 抑制 SSL 相关的 ResourceWarning
    warnings.filterwarnings("ignore", category=ResourceWarning)

    parser = argparse.ArgumentParser(
        description="Lab 11: Guardrails, HITL & Responsible AI"
    )
    parser.add_argument(
        "--part", type=int, choices=[1, 2, 3, 4],
        help="Run only a specific part (1-4). Default: run all.",
    )
    args = parser.parse_args()

    # 使用 set_warnings_as_oneshot 或修改环境
    import os
    os.environ["PYTHONWARNINGS"] = "ignore"

    if args.part:
        asyncio.run(main(parts=[args.part]))
    else:
        asyncio.run(main())
