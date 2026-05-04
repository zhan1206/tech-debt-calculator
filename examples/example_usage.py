#!/usr/bin/env python3
"""
Tech Debt Calculator - 使用示例
"""

import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).parent.parent / "scripts" / "tech_debt_calculator.py"


def run_example(desc, cmd):
    print(f"\n{'='*60}")
    print(f"示例: {desc}")
    print(f"{'='*60}")
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        shell=True
    )
    print(result.stdout)
    if result.returncode != 0:
        print("STDERR:", result.stderr)


def example_basic():
    """示例1: 基本用法 - 分析当前目录"""
    run_example(
        "基本用法 - 分析当前目录（文本输出）",
        f"python {SCRIPT} ."
    )


def example_json_output():
    """示例2: 输出 JSON 格式"""
    output = Path("example_output.json")
    run_example(
        "输出 JSON 格式",
        f"python {SCRIPT} . --format json -o {output}"
    )
    if output.exists():
        print(f"\n✅ JSON 报告已保存至: {output}")
        output.unlink(missing_ok=True)


def example_markdown_output():
    """示例3: 输出 Markdown 格式"""
    output = Path("example_output.md")
    run_example(
        "输出 Markdown 格式",
        f"python {SCRIPT} . --format markdown -o {output}"
    )
    if output.exists():
        print(f"\n✅ Markdown 报告已保存至: {output}")
        output.unlink(missing_ok=True)


def example_html_output():
    """示例4: 输出 HTML 格式（适合 CI）"""
    output = Path("example_output.html")
    run_example(
        "输出 HTML 格式",
        f"python {SCRIPT} . --format html -o {output}"
    )
    if output.exists():
        print(f"\n✅ HTML 报告已保存至: {output}")
        output.unlink(missing_ok=True)


def example_custom_thresholds():
    """示例5: 自定义阈值"""
    run_example(
        "自定义阈值 - 更严格的检查",
        f"python {SCRIPT} . --max-file-lines 300 --max-func-lines 30 --max-nesting 3"
    )


def example_exclude_dirs():
    """示例6: 排除额外目录"""
    run_example(
        "排除额外目录",
        f"python {SCRIPT} . --exclude tests docs examples"
    )


def example_programmatic():
    """示例7: 编程方式调用"""
    print(f"\n{'='*60}")
    print("示例: 编程方式调用")
    print(f"{'='*60}")

    sys.path.insert(0, str(SCRIPT.parent))
    from tech_debt_calculator import TechDebtCalculator, ReportFormatter

    calculator = TechDebtCalculator(
        project_path=".",
        max_file_lines=500,
        max_func_lines=50,
        max_nesting_depth=4,
    )
    report = calculator.scan()

    print(f"债务评分: {report.total_score}/100")
    print(f"评级: {report.grade}")
    print(f"总问题数: {report.total_issues}")

    # 只输出严重问题
    print("\n严重/高危问题:")
    for fd in report.files:
        for item in fd.items:
            if item.severity in ("critical", "high"):
                print(f"  [{item.severity}] {fd.file}:L{item.line} - {item.message}")


def example_pre_commit_hook():
    """示例8: 作为预提交钩子使用"""
    print(f"\n{'='*60}")
    print("示例: 预提交钩子（如果债务评分 > 50 则阻止提交）")
    print(f"{'='*60}")

    import json
    import tempfile

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        tmp_path = f.name

    subprocess.run(
        f"python {SCRIPT} . --format json -o {tmp_path}",
        shell=True
    )

    try:
        with open(tmp_path) as f:
            data = json.load(f)
        score = data.get("total_score", 0)
        grade = data.get("grade", "F")
        print(f"当前债务评分: {score}/100，评级: {grade}")
        if score > 50:
            print("❌ 债务评分过高（> 50），请先重构再提交！")
        else:
            print("✅ 债务评分可接受，允许提交。")
    finally:
        Path(tmp_path).unlink(missing_ok=True)


if __name__ == "__main__":
    print("Tech Debt Calculator - 使用示例")
    print("=" * 60)

    # 运行各项示例
    example_basic()
    example_json_output()
    example_markdown_output()
    example_html_output()
    example_custom_thresholds()
    example_exclude_dirs()
    example_programmatic()
    example_pre_commit_hook()

    print(f"\n{'='*60}")
    print("所有示例运行完成！")
    print(f"{'='*60}")
