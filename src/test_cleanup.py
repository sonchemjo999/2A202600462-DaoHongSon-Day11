"""Test SSL cleanup fix."""
import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).resolve().parent))

async def test_cleanup():
    """Test that cleanup prevents SSL errors."""
    print("Testing Part 3 with cleanup fix...")
    from main import part3_testing
    try:
        await part3_testing()
        print("\n✅ Test completed successfully!")
        return True
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        return False

if __name__ == "__main__":
    result = asyncio.run(test_cleanup())
    sys.exit(0 if result else 1)
