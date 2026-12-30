#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
通用图数据收集与整理工具
gdata.py - 主命令行工具
"""

import argparse
import csv
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from collections import defaultdict, Counter

# 项目根目录
ROOT = Path(__file__).parent.parent
RAW_DIR = ROOT / "raw"
ORGANIZED_DIR = ROOT / "organized"
REPORTS_DIR = ROOT / "reports"


def ensure_dirs():
    """确保目录结构存在"""
    for d in [RAW_DIR, ORGANIZED_DIR, REPORTS_DIR]:
        d.mkdir(parents=True, exist_ok=True)


def load_csv(filepath):
    """加载 CSV 文件"""
    with open(filepath, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        return list(reader)


def save_csv(data, filepath):
    """保存为 CSV"""
    if not data:
        return
    with open(filepath, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)


def normalize_id(id_value):
    """标准化 ID：去除空白，转字符串"""
    if id_value is None:
        return ""
    return str(id_value).strip()


def cmd_collect(args):
    """收集命令：从 raw/ 读取原始数据"""
    print("📂 收集原始数据...")
    print(f"   数据目录: {RAW_DIR}")
    
    if not RAW_DIR.exists() or not any(RAW_DIR.iterdir()):
        print("⚠️  raw/ 目录为空，请放入数据文件")
        return
    
    files = list(RAW_DIR.glob("*"))
    print(f"✅ 发现 {len(files)} 个文件/目录:")
    for f in files:
        size = f.stat().st_size if f.is_file() else 0
        print(f"   - {f.name} ({size} bytes)")


def cmd_organize(args):
    """整理命令：统一格式、去重、清洗"""
    print("🔧 整理图数据...")
    
    # 查找节点和边文件
    node_files = list(RAW_DIR.glob("*node*.csv")) + list(RAW_DIR.glob("*节点*.csv"))
    edge_files = list(RAW_DIR.glob("*edge*.csv")) + list(RAW_DIR.glob("*边*.csv"))
    
    if not node_files:
        print("⚠️  未找到节点文件（*node*.csv 或 *节点*.csv）")
        return
    
    # 合并所有节点文件
    all_nodes = []
    for nf in node_files:
        print(f"   读取节点文件: {nf.name}")
        all_nodes.extend(load_csv(nf))
    
    # 标准化节点 ID
    for node in all_nodes:
        if 'id' in node:
            node['id'] = normalize_id(node['id'])
    
    # 节点去重（按 ID）
    unique_nodes = {}
    for node in all_nodes:
        nid = node.get('id', '')
        if nid not in unique_nodes:
            unique_nodes[nid] = node
    
    all_nodes = list(unique_nodes.values())
    print(f"   节点数: {len(all_nodes)} (去重后)")
    
    # 保存节点
    nodes_path = ORGANIZED_DIR / "nodes.csv"
    save_csv(all_nodes, nodes_path)
    print(f"✅ 节点已保存: {nodes_path}")
    
    # 处理边文件（如果有）
    if edge_files:
        all_edges = []
        for ef in edge_files:
            print(f"   读取边文件: {ef.name}")
            all_edges.extend(load_csv(ef))
        
        # 标准化边的 source/target
        for edge in all_edges:
            edge['source'] = normalize_id(edge.get('source', ''))
            edge['target'] = normalize_id(edge.get('target', ''))
        
        # 边去重（按 source+target+type）
        unique_edges = {}
        for edge in all_edges:
            key = (edge.get('source', ''), edge.get('target', ''), edge.get('type', ''))
            if key not in unique_edges:
                unique_edges[key] = edge
        
        all_edges = list(unique_edges.values())
        print(f"   边数: {len(all_edges)} (去重后)")
        
        edges_path = ORGANIZED_DIR / "edges.csv"
        save_csv(all_edges, edges_path)
        print(f"✅ 边已保存: {edges_path}")
    else:
        print("⚠️  未找到边文件，跳过")
    
    # 生成元数据
    meta = {
        "generated_at": datetime.now().isoformat(),
        "node_count": len(all_nodes),
        "edge_count": len(all_edges) if edge_files else 0,
        "source_files": {
            "nodes": [f.name for f in node_files],
            "edges": [f.name for f in edge_files] if edge_files else []
        }
    }
    meta_path = ORGANIZED_DIR / "meta.json"
    with open(meta_path, 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print(f"✅ 元数据已保存: {meta_path}")


def cmd_validate(args):
    """校验命令：检测数据质量问题"""
    print("🔍 校验图数据...")
    
    nodes_path = ORGANIZED_DIR / "nodes.csv"
    edges_path = ORGANIZED_DIR / "edges.csv"
    
    if not nodes_path.exists():
        print("❌ 未找到 organized/nodes.csv，请先运行 organize")
        return
    
    # 加载节点
    nodes = load_csv(nodes_path)
    node_ids = set(n['id'] for n in nodes if 'id' in n)
    
    issues = []
    
    # 检查节点 ID 缺失
    missing_id = [n for n in nodes if not n.get('id')]
    if missing_id:
        issues.append(f"节点 ID 缺失: {len(missing_id)} 个")
    
    # 检查重复节点
    id_counts = Counter(n['id'] for n in nodes if n.get('id'))
    duplicates = {k: v for k, v in id_counts.items() if v > 1}
    if duplicates:
        issues.append(f"重复节点 ID: {len(duplicates)} 个")
    
    # 检查边（如果有）
    if edges_path.exists():
        edges = load_csv(edges_path)
        
        # 检查边的 source/target 缺失
        missing_source = [e for e in edges if not e.get('source')]
        missing_target = [e for e in edges if not e.get('target')]
        if missing_source:
            issues.append(f"边 source 缺失: {len(missing_source)} 个")
        if missing_target:
            issues.append(f"边 target 缺失: {len(missing_target)} 个")
        
        # 检查悬挂边（端点不在节点表中）
        dangling = []
        for e in edges:
            src = e.get('source', '')
            tgt = e.get('target', '')
            if src and src not in node_ids:
                dangling.append(f"{src} -> {tgt}")
            if tgt and tgt not in node_ids:
                dangling.append(f"{src} -> {tgt}")
        if dangling:
            issues.append(f"悬挂边: {len(dangling)} 个")
    
    # 输出报告
    if issues:
        print(f"⚠️  发现 {len(issues)} 个问题:")
        for issue in issues:
            print(f"   - {issue}")
    else:
        print("✅ 数据校验通过")
    
    return issues


def cmd_report(args):
    """报告命令：生成统计报告"""
    print("📊 生成统计报告...")
    
    nodes_path = ORGANIZED_DIR / "nodes.csv"
    edges_path = ORGANIZED_DIR / "edges.csv"
    
    if not nodes_path.exists():
        print("❌ 未找到 organized/nodes.csv，请先运行 organize")
        return
    
    nodes = load_csv(nodes_path)
    node_count = len(nodes)
    node_ids = set(n['id'] for n in nodes if 'id' in n)
    
    # 节点统计
    node_labels = Counter(n.get('label', 'unknown') for n in nodes)
    
    # 边统计
    edge_count = 0
    degree_dist = defaultdict(int)
    if edges_path.exists():
        edges = load_csv(edges_path)
        edge_count = len(edges)
        
        # 计算度数
        degree = defaultdict(int)
        for e in edges:
            src = e.get('source', '')
            tgt = e.get('target', '')
            if src:
                degree[src] += 1
            if tgt:
                degree[tgt] += 1
        
        # 度数分布
        for d in degree.values():
            degree_dist[d] += 1
    
    # 孤立节点：没有出现在任何边中的节点
    if edges_path.exists():
        nodes_with_degree = set(degree.keys())
        isolated = len(node_ids - nodes_with_degree)
    else:
        isolated = node_count
    
    # 生成报告
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_path = REPORTS_DIR / f"report_{timestamp}.md"
    
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write("# 图数据统计报告\n\n")
        f.write(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        
        f.write("## 基本统计\n\n")
        f.write(f"- **节点数**: {node_count}\n")
        f.write(f"- **边数**: {edge_count}\n")
        f.write(f"- **孤立节点**: {isolated} ({isolated/node_count*100:.1f}%)\n\n")
        
        f.write("## 节点标签分布\n\n")
        for label, count in node_labels.most_common():
            f.write(f"- {label}: {count}\n")
        f.write("\n")
        
        if degree_dist:
            f.write("## 度数分布\n\n")
            for deg in sorted(degree_dist.keys()):
                f.write(f"- 度数 {deg}: {degree_dist[deg]} 个节点\n")
            f.write("\n")
    
    print(f"✅ 报告已生成: {report_path}")
    
    # 打印摘要
    print(f"\n📈 摘要:")
    print(f"   节点: {node_count}, 边: {edge_count}")
    print(f"   孤立节点: {isolated} ({isolated/node_count*100:.1f}%)")


def cmd_pipeline(args):
    """流水线命令：一键执行全流程"""
    print("🚀 启动图数据处理流水线...\n")
    
    ensure_dirs()
    
    print("=" * 50)
    cmd_collect(args)
    print("=" * 50)
    
    cmd_organize(args)
    print("=" * 50)
    
    issues = cmd_validate(args)
    print("=" * 50)
    
    cmd_report(args)
    print("=" * 50)
    
    print("\n✅ 流水线完成!")


def main():
    parser = argparse.ArgumentParser(
        description="通用图数据收集与整理工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python gdata.py pipeline          # 一键执行全流程
  python gdata.py collect           # 收集原始数据
  python gdata.py organize         # 整理数据
  python gdata.py validate         # 校验数据质量
  python gdata.py report           # 生成统计报告
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='子命令')
    
    # collect 命令
    subparsers.add_parser('collect', help='收集原始数据')
    
    # organize 命令
    subparsers.add_parser('organize', help='整理图数据')
    
    # validate 命令
    subparsers.add_parser('validate', help='校验数据质量')
    
    # report 命令
    subparsers.add_parser('report', help='生成统计报告')
    
    # pipeline 命令
    subparsers.add_parser('pipeline', help='一键执行全流程')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    ensure_dirs()
    
    if args.command == 'collect':
        cmd_collect(args)
    elif args.command == 'organize':
        cmd_organize(args)
    elif args.command == 'validate':
        cmd_validate(args)
    elif args.command == 'report':
        cmd_report(args)
    elif args.command == 'pipeline':
        cmd_pipeline(args)


if __name__ == '__main__':
    main()
