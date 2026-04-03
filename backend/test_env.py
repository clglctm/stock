#!/usr/bin/env python3
"""测试环境变量加载"""
import os
from dotenv import load_dotenv

load_dotenv()

print(f'当前目录: {os.getcwd()}')
print(f'DATABASE_URL: {os.getenv("DATABASE_URL")}')
