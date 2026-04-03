#!/usr/bin/env python3
"""
股票分析 CLI 工具安装脚本

使用方法:
    cd backend
    pip install -e .

或者直接使用:
    python cli/main.py --help
"""

from setuptools import setup, find_packages

setup(
    name='stock-analysis-cli',
    version='1.0.0',
    description='股票分析 CLI 工具',
    author='股票分析团队',
    packages=find_packages(),
    install_requires=[
        'typer>=0.9.0',
        'click>=8.1.0',
        'httpx>=0.25.0',
        'uvicorn>=0.24.0',
    ],
    entry_points={
        'console_scripts': [
            'stock-cli=cli.main:main',
        ],
    },
    python_requires='>=3.8',
)
