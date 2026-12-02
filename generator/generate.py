#!/usr/bin/env python3
"""Старая команда, оставлена для совместимости: python generator/generate.py <content_name>

Теперь собирает страницу через build.py (общие данные из content/_*.yaml,
запись без замены \\n на \\r\\n). Для всех страниц и проверки используйте build.py:
    python generator/build.py --check
"""
import os
import sys

sys.dont_write_bytecode = True  # не создавать generator/__pycache__
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402

if __name__ == '__main__':
    if len(sys.argv) != 2:
        print("Usage: python generate.py <content_name>")
        sys.exit(1)
    sys.argv = [sys.argv[0], sys.argv[1]]
    build.main()
