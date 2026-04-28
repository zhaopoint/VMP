#!/usr/bin/env python3
"""
启动开发服务器（uvicorn）
用法：python scripts/dev.py
"""
import subprocess
import sys

if __name__ == "__main__":
    cmd = [
        sys.executable, "-m", "uvicorn",
        "main:app",
        "--host", "0.0.0.0",
        "--port", "8000",
        "--reload",
        "--reload-dir", "app",
        "--log-level", "debug",
    ]
    subprocess.run(cmd)
