#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
为所有 Markdown 文件添加 HTML 导航头部
"""

import os
from pathlib import Path

# HTML 头部模板
HTML_HEADER = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ 
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            line-height: 1.6; 
            color: #333;
            background: #f5f5f5;
            padding: 20px;
        }}
        .container {{ 
            max-width: 800px; 
            margin: 0 auto;
            background: white;
            border-radius: 10px;
            padding: 30px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        .back-button {{
            display: inline-block;
            padding: 10px 20px;
            background: #3498db;
            color: white;
            text-decoration: none;
            border-radius: 20px;
            font-size: 0.9em;
            margin-bottom: 20px;
            transition: background 0.3s;
        }}
        .back-button:hover {{
            background: #2980b9;
        }}
        h1 {{ 
            font-size: 1.8em; 
            margin-bottom: 15px; 
            color: #2c3e50;
        }}
        h2 {{ 
            font-size: 1.4em; 
            margin: 20px 0 10px; 
            color: #34495e;
            border-bottom: 2px solid #3498db;
            padding-bottom: 5px;
        }}
        h3 {{ 
            font-size: 1.2em; 
            margin: 15px 0 8px; 
            color: #7f8c8d;
        }}
        p {{ margin-bottom: 15px; }}
        ul, ol {{ margin-left: 20px; margin-bottom: 15px; }}
        li {{ margin-bottom: 8px; }}
        code {{ 
            background: #f8f9fa; 
            padding: 2px 6px; 
            border-radius: 4px;
            font-family: "Courier New", monospace;
        }}
        pre {{ 
            background: #f8f9fa; 
            padding: 15px; 
            border-radius: 8px; 
            overflow-x: auto;
            margin-bottom: 15px;
        }}
        blockquote {{
            border-left: 4px solid #3498db;
            padding-left: 15px;
            margin: 15px 0;
            color: #7f8c8d;
        }}
        @media (max-width: 480px) {{
            body {{ padding: 10px; }}
            .container {{ padding: 20px; }}
            h1 {{ font-size: 1.5em; }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <a href="../MOBILE-INDEX.html" class="back-button">← 返回花样索引</a>
"""

HTML_FOOTER = """
    </div>
</body>
</html>
"""

def extract_title(content):
    """从 Markdown 内容提取标题"""
    lines = content.split('\n')
    for line in lines:
        if line.startswith('# '):
            return line[2:].strip()
    return "绳编花样教程"

def process_markdown_file(filepath):
    """处理单个 Markdown 文件"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 提取标题
        title = extract_title(content)
        
        # 创建 HTML 版本
        html_content = HTML_HEADER.format(title=title) + content + HTML_FOOTER
        
        # 保存为 HTML 文件
        html_filepath = filepath.with_suffix('.html')
        with open(html_filepath, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        print(f"✅ 已处理: {filepath.name} -> {html_filepath.name}")
        return True
        
    except Exception as e:
        print(f"❌ 处理失败: {filepath.name} - {e}")
        return False

def main():
    """主函数"""
    patterns_dir = Path(__file__).parent.parent / "patterns"
    
    if not patterns_dir.exists():
        print(f"❌ 目录不存在: {patterns_dir}")
        return
    
    # 查找所有 Markdown 文件
    md_files = list(patterns_dir.rglob("*.md"))
    
    print(f"📚 找到 {len(md_files)} 个 Markdown 文件")
    print("=" * 50)
    
    success_count = 0
    for md_file in md_files:
        if process_markdown_file(md_file):
            success_count += 1
    
    print("=" * 50)
    print(f"✅ 成功处理 {success_count}/{len(md_files)} 个文件")
    print("\n💡 提示：现在每个 Markdown 文件都有对应的 HTML 版本，包含返回按钮")

if __name__ == '__main__':
    main()