"""错题工坊 CuotiStudio 桌面版入口。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.ui_main import main  # noqa: E402

if __name__ == "__main__":
    main()
