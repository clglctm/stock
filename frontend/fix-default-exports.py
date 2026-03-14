#!/usr/bin/env python3
import os
import re
import sys

def fix_default_exports(filepath):
    """Replace 'export { default as' with 'export { default as // Temporarily disabled'"""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
        f.seek(0)
        content = re.sub(r"export \{ default as ([^\}]+?)\} from '([^'\n]+?)\};\n",
                        r"export { // Temporarily disabled: default as \1\} from '\2\};\n",
                        content)
        f.seek(0)
        f.write(content)

if __name__ == '__main__':
    src_dir = '/Users/chenli/Desktop/AI 编程/股票分析/frontend/src'

    # Process components
    for root, dirs, files in os.walk(src_dir):
        if root == src_dir:
            continue

        for dirpath, dirnames, filenames in os.walk(root):
            for filename in filenames:
                if filename.endswith('.tsx'):
                    filepath = os.path.join(dirpath, filename)
                    fix_default_exports(filepath)

    print(f"Processed: {filepath}")
