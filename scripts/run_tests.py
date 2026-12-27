"""اجرای همه آزمون‌ها و ثبت نتیجه در docs/phase3/test-results.txt."""
import platform
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def output(command):
    return subprocess.run(
        command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )


result = output([sys.executable, "-X", "utf8", "-m", "unittest", "discover", "-s", "tests", "-v"])
header = (
    f"Date: {datetime.now():%Y-%m-%d %H:%M}\n"
    f"Python: {platform.python_version()} ({platform.system()})\n"
    f"Commit: {output(['git', 'rev-parse', '--short', 'HEAD']).stdout.strip()}\n\n"
)
report = header + result.stdout + result.stderr
(ROOT / "docs" / "phase3" / "test-results.txt").write_text(report, encoding="utf-8")
print(report)
sys.exit(result.returncode)
