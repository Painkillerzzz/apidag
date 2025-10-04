#!/usr/bin/env python3
"""
Pipeline可视化工具
将Pipeline的YAML文件转换为DAG图的文本表示
"""
import yaml
import sys
from collections import defaultdict
from typing import Dict, List, Set


def load_pipeline(filepath: str) -> dict:
    """加载Pipeline YAML文件"""
    with open(filepath, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def build_dependency_graph(steps: List[dict]) -> Dict[str, Set[str]]:
    """构建依赖关系图"""
    graph = defaultdict(set)
    
    for step in steps:
        step_id = step["id"]
        depends_on = step.get("depends_on", [])
        
        for dep in depends_on:
            graph[step_id].add(dep)
    
    return dict(graph)


def get_step_info(step: dict) -> str:
    """获取步骤的简要信息"""
    info = f"{step['id']} [{step['model']}]"
    
    if step.get("parallel_for"):
        info += " (并行)"
    
    if step.get("description"):
        info += f"\n  描述: {step['description']}"
    
    return info


def visualize_dag(pipeline: dict):
    """可视化DAG"""
    print("=" * 70)
    print(f"Pipeline: {pipeline.get('name', 'unnamed')}")
    print(f"描述: {pipeline.get('description', 'N/A')}")
    print("=" * 70)
    
    # 打印参数
    params = pipeline.get("params", {})
    if params:
        print("\n📋 全局参数:")
        for key, value in params.items():
            print(f"  • {key} = {value}")
    
    # 获取步骤
    steps = pipeline.get("steps", [])
    step_dict = {s["id"]: s for s in steps}
    
    # 构建依赖图
    dependency_graph = build_dependency_graph(steps)
    
    # 打印步骤
    print(f"\n🔄 步骤列表 (共{len(steps)}个):")
    print()
    
    for i, step in enumerate(steps, 1):
        step_id = step["id"]
        
        # 步骤编号和基本信息
        print(f"{i}. {step_id}")
        print(f"   模型: {step['model']}")
        
        if step.get("description"):
            print(f"   描述: {step['description']}")
        
        # 依赖关系
        if step_id in dependency_graph:
            deps = dependency_graph[step_id]
            print(f"   依赖: {', '.join(deps)}")
        
        # 并行执行
        if step.get("parallel_for"):
            print(f"   并行执行: {step['parallel_for']}")
        
        # 输入来源
        if step.get("inputs_from"):
            print(f"   输入来源:")
            for input_name, ref in step["inputs_from"].items():
                print(f"     • {input_name} ← {ref}")
        
        # 输出
        if step.get("outputs"):
            print(f"   输出: {', '.join(step['outputs'].keys())}")
        
        print()
    
    # 打印DAG图
    print("📊 依赖关系图 (DAG):")
    print()
    print_dag_tree(steps, dependency_graph)
    
    # 打印执行层级
    print("\n⚡ 执行层级 (同一层级的步骤可并行):")
    print()
    print_execution_levels(steps, dependency_graph)


def print_dag_tree(steps: List[dict], dependency_graph: Dict[str, Set[str]]):
    """打印DAG树形结构"""
    
    # 找到根节点（没有依赖的步骤）
    all_steps = {s["id"] for s in steps}
    roots = [sid for sid in all_steps if sid not in dependency_graph or not dependency_graph[sid]]
    
    # 反向图：谁依赖于我
    reverse_graph = defaultdict(set)
    for step_id, deps in dependency_graph.items():
        for dep in deps:
            reverse_graph[dep].add(step_id)
    
    # 递归打印树
    visited = set()
    
    def print_tree(node: str, prefix: str = "", is_last: bool = True):
        if node in visited:
            return
        visited.add(node)
        
        # 打印当前节点
        connector = "└── " if is_last else "├── "
        print(f"{prefix}{connector}{node}")
        
        # 打印子节点
        children = sorted(reverse_graph.get(node, []))
        if children:
            new_prefix = prefix + ("    " if is_last else "│   ")
            for i, child in enumerate(children):
                is_last_child = (i == len(children) - 1)
                print_tree(child, new_prefix, is_last_child)
    
    # 打印所有根节点
    for i, root in enumerate(sorted(roots)):
        print_tree(root, "", i == len(roots) - 1)


def print_execution_levels(steps: List[dict], dependency_graph: Dict[str, Set[str]]):
    """打印执行层级"""
    
    # 拓扑排序获取层级
    in_degree = defaultdict(int)
    all_steps = {step["id"] for step in steps}
    
    for step_id in all_steps:
        if step_id not in in_degree:
            in_degree[step_id] = 0
    
    for step_id, deps in dependency_graph.items():
        for dep in deps:
            in_degree[step_id] += 1
    
    # BFS分层
    current_level = [sid for sid in all_steps if in_degree[sid] == 0]
    level_num = 1
    
    while current_level:
        print(f"层级 {level_num}: {', '.join(sorted(current_level))}")
        
        next_level = []
        for step_id in current_level:
            # 减少依赖此步骤的其他步骤的入度
            for other_step, deps in dependency_graph.items():
                if step_id in deps:
                    in_degree[other_step] -= 1
                    if in_degree[other_step] == 0:
                        next_level.append(other_step)
        
        current_level = next_level
        level_num += 1


def main():
    """主函数"""
    if len(sys.argv) < 2:
        print("用法: python visualize_pipeline.py <pipeline.yaml>")
        print()
        print("示例:")
        print("  python visualize_pipeline.py example_pipeline/comic_generation.yaml")
        sys.exit(1)
    
    filepath = sys.argv[1]
    
    try:
        pipeline = load_pipeline(filepath)
        visualize_dag(pipeline)
    except Exception as e:
        print(f"❌ 错误: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

