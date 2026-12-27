from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import sys
from html.parser import HTMLParser
from collections import Counter

html = Path("index.html").read_text(encoding="utf-8")

print("===== NEXUS AUTOMATED VERIFICATION =====")

# 1. Duplicate HTML IDs (quoted and unquoted)
class IDParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key.lower() == "id" and value:
                self.ids.append(value)

parser = IDParser()
parser.feed(html)

duplicates = sorted(
    key for key, count in Counter(parser.ids).items()
    if count > 1
)

if duplicates:
    print("FAIL: Duplicate HTML IDs:", duplicates)
    sys.exit(1)

print("PASS: No duplicate HTML IDs")
print("Total IDs checked:", len(parser.ids))

# 2. Script tag balance
opens = len(re.findall(r'<script\b', html, re.I))
closes = len(re.findall(r'</script\s*>', html, re.I))

if opens != closes:
    print("FAIL: Script tag mismatch", opens, closes)
    sys.exit(1)

print("PASS: Script tags balanced:", opens)

# 3. Only allow empty innerHTML clearing
assignments = list(re.finditer(r'\.innerHTML\s*=', html))
safe = list(re.finditer(
    r'\.innerHTML\s*=\s*([\'"])\s*\1',
    html
))

if len(assignments) != len(safe):
    print("FAIL: Unsafe innerHTML assignment detected")
    sys.exit(1)

print("PASS: No dynamic innerHTML assignments")

# 4. JavaScript syntax
node = shutil.which("node")
if not node:
    print("FAIL: Node.js unavailable")
    sys.exit(1)

scripts = re.findall(
    r'<script\b[^>]*>(.*?)</script\s*>',
    html,
    re.I | re.S
)

with tempfile.TemporaryDirectory() as temp:
    for i, script in enumerate(scripts, 1):
        path = Path(temp) / f"script-{i}.js"
        path.write_text(script, encoding="utf-8")

        result = subprocess.run(
            [node, "--check", str(path)],
            capture_output=True,
            text=True
        )

        if result.returncode:
            print(f"FAIL: JavaScript script {i}")
            print(result.stderr)
            sys.exit(1)

        print(f"PASS: JavaScript script {i}")

print("\nALL NEXUS CHECKS PASSED")
