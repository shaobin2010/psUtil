import os
import sys
from pathlib import Path

# GUI 测试要在无显示环境下跑，必须在导入 PyQt 之前设置
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
