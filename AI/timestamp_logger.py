import sys
import datetime

# 표준 입력(stdin)에서 한 줄씩 읽어서 타임스탬프를 붙여 출력
try:
    for line in sys.stdin:
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        sys.stdout.write(f"[{now}] {line}")
        sys.stdout.flush()
except KeyboardInterrupt:
    pass
