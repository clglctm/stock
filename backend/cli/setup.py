#!/usr/bin/env python3
"""
股票分析 CLI 工具安装脚本

使用方法:
    cd backend
    pip install -e .

或者直接使用:
    python cli/main.py --help

安装后可使用以下命令:
    stock-cli --help              # 查看帮助
    stock-cli version             # 查看版本
    stock-cli predict knn --stock 000001 --days 3
    stock-cli predict lstm --stock 000001
    stock-cli predict dqn --stock 000001
    stock-cli predict ensemble --stock 000001
    stock-cli batch knn --all
    stock-cli batch lstm-signals --limit 100
    stock-cli model list --stock 000001 --type all
    stock-cli status server
"""

from setuptools import setup, find_packages

setup(
    name='stock-analysis-cli',
    version='1.1.0',
    description='股票分析 CLI 工具 - 提供预测、训练、数据管理等功能',
    author='股票分析团队',
    packages=find_packages(),
    install_requires=[
        'typer>=0.9.0',
        'click>=8.1.0',
        'httpx>=0.25.0',
        'rich>=13.0.0',  # 增强终端输出
    ],
    entry_points={
        'console_scripts': [
            'stock-cli=cli.main:main',
        ],
    },
    python_requires='>=3.8',
    classifiers=[
        'Development Status :: 4 - Beta',
        'Intended Audience :: Developers',
        'Intended Audience :: Financial and Insurance Industry',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
    ],
    keywords='stock analysis CLI tool finance prediction',
)
