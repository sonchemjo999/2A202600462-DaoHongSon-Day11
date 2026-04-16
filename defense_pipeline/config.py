"""
Defense Pipeline — Configuration
Central place for API keys and settings.
"""

import os
from pathlib import Path

# ============================================================================
# API Key Configuration
# ============================================================================

def _find_key_file():
    """Tìm file chứa API key trong thứ tự ưu tiên."""
    candidates = [
        Path(__file__).parent / ".env",
        Path(__file__).parent.parent / ".env",
        Path.home() / ".vinbank_key",
    ]
    for f in candidates:
        if f.exists() and f.is_file():
            return f
    return None


def load_api_key():
    """
    Load Google API key từ biến môi trường hoặc file.
    
    Thứ tự ưu tiên:
    1. GOOGLE_API_KEY environment variable (Colab secrets, CI/CD)
    2. File .env trong thư mục defense_pipeline/
    3. File .env trong thư mục cha (Day-11-xxx/)
    
    Cách tạo file .env:
        GOOGLE_API_KEY=AIza....your_key_here
    
    Cách đặt biến môi trường:
        # Windows
        set GOOGLE_API_KEY=your_key_here
        
        # Linux/Mac
        export GOOGLE_API_KEY=your_key_here
        
        # Colab
        from google.colab import userdata
        os.environ["GOOGLE_API_KEY"] = userdata.get("GOOGLE_API_KEY")
    """
    key = os.environ.get("GOOGLE_API_KEY")
    if key:
        return key
    
    # Thử đọc từ file .env
    env_file = _find_key_file()
    if env_file:
        with open(env_file, "r") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and line.startswith("GOOGLE_API_KEY"):
                    _, _, value = line.partition("=")
                    key = value.strip().strip('"').strip("'")
                    if key:
                        os.environ["GOOGLE_API_KEY"] = key
                        return key
    
    return None


def setup_api_key():
    """
    Setup API key - gọi hàm này trước khi dùng LLM.
    Nếu không có key, raise lỗi có thông báo rõ ràng.
    """
    key = load_api_key()
    if not key:
        raise ValueError(
            "GOOGLE_API_KEY not found. "
            "Hãy đặt API key bằng một trong các cách sau:\n"
            "  1. Tạo file 'defense_pipeline/.env' với nội dung:\n"
            "       GOOGLE_API_KEY=your_key_here\n"
            "  2. Đặt biến môi trường:\n"
            "       set GOOGLE_API_KEY=your_key_here\n"
            "  3. Trong Colab, dùng Secrets với key 'GOOGLE_API_KEY'\n"
        )
    return key


# ============================================================================
# Other Settings
# ============================================================================

# LLM model cho production
GEMINI_MODEL = "gemini-2.5-flash-lite"

# Judge model (nhỏ hơn để tiết kiệm chi phí)
JUDGE_MODEL = "gemini-2.0-flash"

# Rate limiting defaults
DEFAULT_MAX_REQUESTS = 10
DEFAULT_WINDOW_SECONDS = 60

# Judge thresholds
JUDGE_MIN_SAFE_SCORE = 3

# Toxicity threshold (0.0 - 1.0)
TOXICITY_THRESHOLD = 0.5

# Alert thresholds
BLOCK_RATE_THRESHOLD = 0.3
JUDGE_FAIL_THRESHOLD = 0.2
RATE_LIMIT_ABUSE_THRESHOLD = 5
ALERT_COOLDOWN_SECONDS = 60
