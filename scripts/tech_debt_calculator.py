#!/usr/bin/env python3
"""
Tech Debt Calculator - 技术债务量化分析工具
分析代码复杂度、TODO/FIXME、重复代码、嵌套深度等，输出量化债务报告
"""

import os
import re
import json
import ast
import hashlib
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from datetime import datetime


# ============================
# 数据结构
# ============================

@dataclass
class DebtItem:
    """单个债务项"""
    file: str
    line: int
    type: str          # complexity / todo / duplication / nesting / large_func / large_file
    severity: str      # low / medium / high / critical
    message: str
    score: int = 0     # 该项扣分数 0-100


@dataclass
class FileDebt:
    """单文件债务"""
    file: str
    items: List[DebtItem] = field(default_factory=list)
    total_score: int = 0
    lines: int = 0
    actionable_count: int = 0   # TODO/FIXME 等可操作项


@dataclass
class DebtReport:
    """债务报告"""
    project_path: str
    generated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    files: List[FileDebt] = field(default_factory=list)
    total_score: int = 0          # 0-100，越低越好
    total_issues: int = 0
    grade: str = "A"              # A/B/C/D/F
    summary: Dict[str, Any] = field(default_factory=dict)


# ============================
# 圈复杂度分析（Python 用 AST）
# ============================

class ComplexityAnalyzer:
    """分析函数/方法的圈复杂度"""

    # 增加复杂度的关键字
    COMPLEXITY_KEYWORDS = {
        'if', 'elif', 'for', 'while', 'except', 'with',
        'assert', 'and', 'or'
    }

    @classmethod
    def analyze_python(cls, code: str, filename: str) -> List[DebtItem]:
        """分析 Python 文件的圈复杂度"""
        items = []
        try:
            tree = ast.parse(code)
        except SyntaxError:
            return items

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                complexity = cls._calculate_complexity(node)
                if complexity >= 15:
                    severity = "critical"
                    score = 15
                elif complexity >= 10:
                    severity = "high"
                    score = 10
                elif complexity >= 5:
                    severity = "medium"
                    score = 5
                else:
                    continue

                items.append(DebtItem(
                    file=filename,
                    line=node.lineno,
                    type="complexity",
                    severity=severity,
                    message=f"函数 `{node.name}` 圈复杂度 = {complexity}（建议 < 10）",
                    score=score
                ))
        return items

    @classmethod
    def _calculate_complexity(cls, node) -> int:
        """计算节点的圈复杂度"""
        complexity = 1  # 基础复杂度
        for child in ast.walk(node):
            if isinstance(child, (ast.If, ast.For, ast.While, ast.ExceptHandler)):
                complexity += 1
            elif isinstance(child, ast.BoolOp):
                complexity += len(child.values) - 1
            elif isinstance(child, (ast.And, ast.Or)):
                complexity += 1
        return complexity

    @classmethod
    def analyze_generic(cls, code: str, filename: str) -> List[DebtItem]:
        """通用语言复杂度分析（JS/TS/Go/Rust 等）"""
        items = []
        lines = code.split('\n')
        pattern = re.compile(
            r'\b(if|else\s+if|for|while|catch|switch|case|&&|\|\|)\b'
        )
        func_pattern = re.compile(
            r'(?:function\s+(\w+)'
            r'|def\s+(\w+)'
            r'|(\w+)\s*\([^)]*\)\s*\{'
            r'|func\s+(\w+))'
        )

        current_func = None
        func_start = 0
        func_complexity = 1
        brace_depth = 0
        in_func = False

        for i, line in enumerate(lines, 1):
            # 检测函数开始
            func_match = func_pattern.search(line)
            if func_match and not in_func:
                if current_func:
                    items = cls._add_func_complexity(
                        items, current_func, func_start, func_complexity, filename
                    )
                # 取第一个非 None 的捕获组作为函数名
                current_func = next((g for g in func_match.groups() if g), "anonymous")
                func_start = i
                func_complexity = 1
                in_func = True
                brace_depth = line.count('{') - line.count('}')

            if in_func:
                matches = pattern.findall(line)
                func_complexity += len(matches)
                brace_depth += line.count('{') - line.count('}')
                if brace_depth <= 0 and '{' in ''.join(lines[func_start-1:i]):
                    in_func = False

        if current_func:
            items = cls._add_func_complexity(
                items, current_func, func_start, func_complexity, filename
            )

        return items

    @classmethod
    def _add_func_complexity(cls, items, func_name, line, complexity, filename):
        if complexity >= 15:
            severity = "critical"
            score = 15
        elif complexity >= 10:
            severity = "high"
            score = 10
        elif complexity >= 5:
            severity = "medium"
            score = 5
        else:
            return items

        items.append(DebtItem(
            file=filename,
            line=line,
            type="complexity",
            severity=severity,
            message=f"函数圈复杂度 ≈ {complexity}（基于关键字统计）",
            score=score
        ))
        return items


# ============================
# TODO/FIXME/XXX 检测
# ============================

class TodoAnalyzer:
    """检测代码中的 TODO/FIXME/XXX/HACK 等注释"""

    TODO_PATTERNS = [
        re.compile(r'#\s*(TODO|FIXME|XXX|HACK|BUG)\b', re.IGNORECASE),
        re.compile(r'//\s*(TODO|FIXME|XXX|HACK|BUG)\b', re.IGNORECASE),
        re.compile(r'/\*\s*(TODO|FIXME|XXX|HACK|BUG)\b', re.IGNORECASE),
        re.compile(r'<!--\s*(TODO|FIXME|XXX|HACK|BUG)\b', re.IGNORECASE),
        re.compile(r'--\s*(TODO|FIXME|XXX|HACK|BUG)\b', re.IGNORECASE),
    ]

    @classmethod
    def analyze(cls, code: str, filename: str) -> List[DebtItem]:
        items = []
        for i, line in enumerate(code.split('\n'), 1):
            for pattern in cls.TODO_PATTERNS:
                match = pattern.search(line)
                if match:
                    tag = match.group(1).upper()
                    severity = "medium" if tag in ("FIXME", "BUG", "XXX") else "low"
                    score = 3 if severity == "medium" else 1
                    items.append(DebtItem(
                        file=filename,
                        line=i,
                        type="todo",
                        severity=severity,
                        message=f"{tag}: {line.strip()[:80]}",
                        score=score
                    ))
                    break
        return items


# ============================
# 代码重复检测
# ============================

class DuplicationAnalyzer:
    """检测重复代码块"""

    def __init__(self, min_lines: int = 6, min_similarity: float = 0.85):
        self.min_lines = min_lines
        self.min_similarity = min_similarity

    def analyze(self, file_contents: Dict[str, str]) -> List[DebtItem]:
        items = []
        files = list(file_contents.keys())
        seen_pairs = set()

        for i in range(len(files)):
            for j in range(i + 1, len(files)):
                f1, f2 = files[i], files[j]
                if (f1, f2) in seen_pairs or (f2, f1) in seen_pairs:
                    continue
                seen_pairs.add((f1, f2))

                similarity = self._calc_similarity(
                    file_contents[f1], file_contents[f2]
                )
                if similarity >= self.min_similarity:
                    severity = "high" if similarity >= 0.95 else "medium"
                    score = 12 if similarity >= 0.95 else 6
                    items.append(DebtItem(
                        file=f1,
                        line=1,
                        type="duplication",
                        severity=severity,
                        message=f"与 {f2} 重复度 {similarity:.0%}，建议抽取公共逻辑",
                        score=score
                    ))

        # 也检测文件内部的重复函数
        for filename, code in file_contents.items():
            internal = self._find_internal_duplicates(code, filename)
            items.extend(internal)

        return items

    def _calc_similarity(self, code1: str, code2: str) -> float:
        """计算两段代码的相似度（基于行指纹）"""
        def normalize(lines):
            return set(
                hashlib.md5(
                    re.sub(r'\s+', '', line).encode()
                ).hexdigest()
                for line in lines
                if line.strip() and not line.strip().startswith('#')
            )

        set1 = normalize(code1.split('\n'))
        set2 = normalize(code2.split('\n'))
        if not set1 and not set2:
            return 0.0
        intersection = len(set1 & set2)
        union = len(set1 | set2)
        return intersection / union if union > 0 else 0.0

    def _find_internal_duplicates(self, code: str, filename: str) -> List[DebtItem]:
        """检测文件内部重复块（修复行号：使用原始行号而非过滤后索引）"""
        items = []
        raw_lines = code.split('\n')
        # 过滤空行和注释（支持 # 和 // 两种注释风格），同时保留原始行号
        indexed = [(idx, line) for idx, line in enumerate(raw_lines, 1)
                   if line.strip()
                   and not line.strip().startswith('#')
                   and not line.strip().startswith('//')]

        seen = {}  # block_hash -> filtered_index
        # +1 确保最后一个可能的块也被检查（off-by-one 修复）
        for i in range(len(indexed) - self.min_lines + 1):
            start_raw = indexed[i][0]  # 原始行号
            block_lines = [indexed[j][1] for j in range(i, i + self.min_lines)]
            block = '\n'.join(block_lines)
            block_hash = hashlib.md5(block.encode()).hexdigest()
            if block_hash in seen:
                prev_filtered = seen[block_hash]
                prev_raw = indexed[prev_filtered][0]
                items.append(DebtItem(
                    file=filename,
                    line=prev_raw,
                    type="duplication",
                    severity="medium",
                    message=f"第 {prev_raw}~{prev_raw + self.min_lines - 1} 行与"
                             f"第 {start_raw}~{start_raw + self.min_lines - 1} 行重复",
                    score=4
                ))
            seen[block_hash] = i

        return items


# ============================
# 嵌套深度检测
# ============================

class NestingAnalyzer:
    """检测过度嵌套的代码"""

    @classmethod
    def analyze(cls, code: str, filename: str, max_depth: int = 4) -> List[DebtItem]:
        items = []
        depth = 0
        in_multiline = False

        for i, line in enumerate(code.split('\n'), 1):
            stripped = line.strip()

            # 跳过空行和注释
            if not stripped or stripped.startswith('#') or stripped.startswith('//'):
                continue

            # 跟踪括号深度
            depth += line.count('{') + line.count('(') + line.count('[')
            depth -= line.count('}') + line.count(')') + line.count(']')

            # 使用缩进判断嵌套（Python）
            if filename.endswith('.py'):
                indent = len(line) - len(line.lstrip())
                depth = indent // 4  # 假设 4 空格缩进

            if depth > max_depth:
                items.append(DebtItem(
                    file=filename,
                    line=i,
                    type="nesting",
                    severity="medium" if depth <= 6 else "high",
                    message=f"嵌套深度 = {depth}（建议 ≤ {max_depth}）",
                    score=5 if depth <= 6 else 10
                ))
                depth = max_depth  # 避免同一块重复报告

        return items


# ============================
# 大函数/大文件检测
# ============================

class SizeAnalyzer:
    """检测过大的函数和文件"""

    MAX_FUNC_LINES = 50
    MAX_FILE_LINES = 500

    @classmethod
    def analyze(cls, code: str, filename: str) -> List[DebtItem]:
        items = []

        # 文件行数检查
        total_lines = len([l for l in code.split('\n') if l.strip()])
        if total_lines > cls.MAX_FILE_LINES:
            items.append(DebtItem(
                file=filename,
                line=1,
                type="large_file",
                severity="high" if total_lines > 1000 else "medium",
                message=f"文件过大 {total_lines} 行（建议 ≤ {cls.MAX_FILE_LINES}）",
                score=8 if total_lines > 1000 else 4
            ))

        # 函数行数检查（Python）
        if filename.endswith('.py'):
            items.extend(cls._analyze_python_funcs(code, filename))
        else:
            items.extend(cls._analyze_generic_funcs(code, filename))

        return items

    @classmethod
    def _analyze_python_funcs(cls, code: str, filename: str) -> List[DebtItem]:
        items = []
        try:
            tree = ast.parse(code)
        except SyntaxError:
            return items

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                end_line = node.end_lineno or node.lineno
                func_lines = end_line - node.lineno + 1
                if func_lines > cls.MAX_FUNC_LINES:
                    items.append(DebtItem(
                        file=filename,
                        line=node.lineno,
                        type="large_func",
                        severity="high" if func_lines > 100 else "medium",
                        message=f"函数 `{node.name}` 过长 {func_lines} 行（建议 ≤ {cls.MAX_FUNC_LINES}）",
                        score=8 if func_lines > 100 else 4
                    ))
        return items

    @classmethod
    def _analyze_generic_funcs(cls, code: str, filename: str) -> List[DebtItem]:
        items = []
        lines = code.split('\n')
        brace_depth = 0
        func_start = None
        func_name = None

        func_pattern = re.compile(
            r'(function\s+(\w+)|def\s+(\w+)|(\w+)\s*\([^)]*\)\s*{)'
        )

        for i, line in enumerate(lines, 1):
            match = func_pattern.search(line)
            if match and func_start is None:
                func_name = match.group(1)
                func_start = i
                brace_depth = line.count('{') - line.count('}')

            if func_start is not None:
                brace_depth += line.count('{') - line.count('}')
                if brace_depth <= 0 and '{' in ''.join(lines[func_start-1:i]):
                    func_lines = i - func_start + 1
                    if func_lines > cls.MAX_FUNC_LINES:
                        items.append(DebtItem(
                            file=filename,
                            line=func_start,
                            type="large_func",
                            severity="high" if func_lines > 100 else "medium",
                            message=f"函数过长约 {func_lines} 行（建议 ≤ {cls.MAX_FUNC_LINES}）",
                            score=8 if func_lines > 100 else 4
                        ))
                    func_start = None
                    func_name = None
                    brace_depth = 0

        return items


# ============================
# 主分析器
# ============================

class TechDebtCalculator:
    """技术债务计算器主类"""

    def __init__(
        self,
        project_path: str,
        exclude_dirs: Optional[List[str]] = None,
        include_extensions: Optional[List[str]] = None,
        max_file_lines: int = 500,
        max_func_lines: int = 50,
        max_nesting_depth: int = 4,
    ):
        self.project_path = Path(project_path).resolve()
        self.exclude_dirs = set(exclude_dirs or [
            '.git', 'node_modules', '__pycache__', '.venv',
            'venv', 'dist', 'build', '.next', 'target', 'vendor'
        ])
        self.include_extensions = set(include_extensions or [
            '.py', '.js', '.ts', '.jsx', '.tsx',
            '.go', '.rs', '.java', '.c', '.cpp', '.h',
            '.rb', '.php', '.swift', '.kt', '.cs',
        ])
        SizeAnalyzer.MAX_FILE_LINES = max_file_lines
        SizeAnalyzer.MAX_FUNC_LINES = max_func_lines
        self.max_nesting_depth = max_nesting_depth

    def scan(self) -> DebtReport:
        """扫描项目并生成债务报告"""
        report = DebtReport(project_path=str(self.project_path))

        # 收集所有文件内容（用于重复检测）
        file_contents: Dict[str, str] = {}

        for filepath in self._iter_files():
            rel_path = str(filepath.relative_to(self.project_path))
            try:
                code = filepath.read_text(encoding='utf-8', errors='ignore')
            except Exception:
                continue

            file_contents[rel_path] = code
            file_debt = self._analyze_file(code, rel_path)
            report.files.append(file_debt)

        # 重复代码检测（跨文件）
        dup_items = DuplicationAnalyzer().analyze(file_contents)
        if dup_items:
            # 将重复项附加到第一个文件的报告里
            first_file = report.files[0] if report.files else None
            for item in dup_items:
                target = next((f for f in report.files if f.file == item.file), first_file)
                if target:
                    target.items.append(item)
                    target.total_score += item.score

        # 计算总分和统计
        self._finalize_report(report)
        return report

    def _iter_files(self):
        """迭代项目中所有符合条件的文件"""
        for root, dirs, files in os.walk(self.project_path):
            dirs[:] = [d for d in dirs if d not in self.exclude_dirs]
            for fname in files:
                fpath = Path(root) / fname
                if fpath.suffix in self.include_extensions:
                    yield fpath

    def _analyze_file(self, code: str, rel_path: str) -> FileDebt:
        """分析单个文件"""
        file_debt = FileDebt(file=rel_path, lines=len(code.split('\n')))

        # 1. 圈复杂度
        if rel_path.endswith('.py'):
            file_debt.items.extend(ComplexityAnalyzer.analyze_python(code, rel_path))
        else:
            file_debt.items.extend(ComplexityAnalyzer.analyze_generic(code, rel_path))

        # 2. TODO/FIXME
        file_debt.items.extend(TodoAnalyzer.analyze(code, rel_path))

        # 3. 嵌套深度
        file_debt.items.extend(
            NestingAnalyzer.analyze(code, rel_path, self.max_nesting_depth)
        )

        # 4. 大函数/大文件
        file_debt.items.extend(SizeAnalyzer.analyze(code, rel_path))

        # 计算文件总分
        file_debt.total_score = min(100, sum(item.score for item in file_debt.items))
        file_debt.actionable_count = sum(
            1 for item in file_debt.items if item.type == "todo"
        )

        return file_debt

    def _finalize_report(self, report: DebtReport):
        """计算报告总分和评级"""
        all_items = [item for fd in report.files for item in fd.items]
        report.total_issues = len(all_items)

        # 总分 = 所有文件的平均分，归一化到 0-100
        if report.files:
            avg_score = sum(fd.total_score for fd in report.files) / len(report.files)
            report.total_score = min(100, int(avg_score))
        else:
            report.total_score = 0

        # 评级
        report.grade = self._calculate_grade(report.total_score)

        # 汇总统计
        report.summary = {
            "files_analyzed": len(report.files),
            "total_lines": sum(fd.lines for fd in report.files),
            "complexity_issues": sum(
                1 for item in all_items if item.type == "complexity"
            ),
            "todo_issues": sum(
                1 for item in all_items if item.type == "todo"
            ),
            "duplication_issues": sum(
                1 for item in all_items if item.type == "duplication"
            ),
            "nesting_issues": sum(
                1 for item in all_items if item.type == "nesting"
            ),
            "large_func_issues": sum(
                1 for item in all_items if item.type == "large_func"
            ),
            "large_file_issues": sum(
                1 for item in all_items if item.type == "large_file"
            ),
            "critical_count": sum(
                1 for item in all_items if item.severity == "critical"
            ),
            "high_count": sum(
                1 for item in all_items if item.severity == "high"
            ),
        }

    def _calculate_grade(self, score: int) -> str:
        """根据分数计算评级"""
        if score <= 10:
            return "A"
        elif score <= 25:
            return "B"
        elif score <= 50:
            return "C"
        elif score <= 75:
            return "D"
        else:
            return "F"


# ============================
# 报告输出格式
# ============================

class ReportFormatter:
    """格式化债务报告"""

    @staticmethod
    def to_text(report: DebtReport) -> str:
        lines = [
            "=" * 60,
            "📊 Tech Debt Calculator - 技术债务分析报告",
            "=" * 60,
            f"项目路径: {report.project_path}",
            f"生成时间: {report.generated_at}",
            "",
            f"🎯 债务评分: {report.total_score}/100",
            f"📈 评级: {report.grade}  {'✅ 健康' if report.grade in 'AB' else '⚠️ 需关注' if report.grade == 'C' else '🚨 严重'}",
            "",
            "--- 统计摘要 ---",
            f"分析文件数:  {report.summary['files_analyzed']}",
            f"总代码行数:  {report.summary['total_lines']}",
            f"总问题数:    {report.total_issues}",
            f"  - 复杂度问题:  {report.summary['complexity_issues']}",
            f"  - TODO/FIXME:  {report.summary['todo_issues']}",
            f"  - 代码重复:    {report.summary['duplication_issues']}",
            f"  - 过度嵌套:    {report.summary['nesting_issues']}",
            f"  - 大函数:      {report.summary['large_func_issues']}",
            f"  - 大文件:      {report.summary['large_file_issues']}",
            f"  - 严重问题:    {report.summary['critical_count']}",
            f"  - 高危问题:    {report.summary['high_count']}",
            "",
            "--- 问题详情（按文件）---",
        ]

        for fd in sorted(report.files, key=lambda x: x.total_score, reverse=True):
            if not fd.items:
                continue
            lines.append("")
            lines.append(f"📄 {fd.file}（评分: {fd.total_score}/100，{fd.lines} 行）")
            for item in sorted(fd.items, key=lambda x: x.score, reverse=True):
                icon = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢"}.get(item.severity, "⚪")
                lines.append(f"  {icon} L{item.line} [{item.type}] {item.message}")

        lines.append("")
        lines.append("=" * 60)
        return "\n".join(lines)

    @staticmethod
    def to_json(report: DebtReport) -> str:
        def serialize(obj):
            if hasattr(obj, '__dict__'):
                return obj.__dict__
            raise TypeError(f"Object of type {type(obj)} is not JSON serializable")

        data = {
            "project_path": report.project_path,
            "generated_at": report.generated_at,
            "total_score": report.total_score,
            "grade": report.grade,
            "total_issues": report.total_issues,
            "summary": report.summary,
            "files": [
                {
                    "file": fd.file,
                    "total_score": fd.total_score,
                    "lines": fd.lines,
                    "actionable_count": fd.actionable_count,
                    "items": [
                        {
                            "line": item.line,
                            "type": item.type,
                            "severity": item.severity,
                            "message": item.message,
                            "score": item.score,
                        }
                        for item in fd.items
                    ],
                }
                for fd in report.files
            ],
        }
        return json.dumps(data, indent=2, ensure_ascii=False, default=serialize)

    @staticmethod
    def to_markdown(report: DebtReport) -> str:
        grade_emoji = {"A": "🟢", "B": "🟡", "C": "🟠", "D": "🔴", "F": "💀"}

        lines = [
            "# 📊 Tech Debt Calculator - 技术债务分析报告",
            "",
            f"> **项目**: `{report.project_path}`",
            f">",
            f"> **债务评分**: **{report.total_score}/100**",
            f"> **评级**: {grade_emoji.get(report.grade, '')} **{report.grade}**",
            f"> **生成时间**: {report.generated_at}",
            "",
            "---",
            "",
            "## 📈 统计摘要",
            "",
            f"| 指标 | 数值 |",
            f"|------|------|",
            f"| 分析文件数 | {report.summary['files_analyzed']} |",
            f"| 总代码行数 | {report.summary['total_lines']} |",
            f"| 总问题数 | {report.total_issues} |",
            f"| 🔴 严重问题 | {report.summary['critical_count']} |",
            f"| 🟠 高危问题 | {report.summary['high_count']} |",
            f"| 复杂度问题 | {report.summary['complexity_issues']} |",
            f"| TODO/FIXME | {report.summary['todo_issues']} |",
            f"| 代码重复 | {report.summary['duplication_issues']} |",
            f"| 过度嵌套 | {report.summary['nesting_issues']} |",
            f"| 大函数 | {report.summary['large_func_issues']} |",
            f"| 大文件 | {report.summary['large_file_issues']} |",
            "",
            "---",
            "",
            "## 📄 问题详情（按评分排序）",
            "",
        ]

        for fd in sorted(report.files, key=lambda x: x.total_score, reverse=True):
            if not fd.items:
                continue
            lines.append(f"### 📄 {fd.file}")
            lines.append(f"> 评分: **{fd.total_score}/100** | 行数: {fd.lines}")
            lines.append("")
            lines.append("| 行号 | 类型 | 严重度 | 说明 | 扣分 |")
            lines.append("|------|------|--------|------|------|")
            for item in sorted(fd.items, key=lambda x: x.score, reverse=True):
                severity_icon = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢"}.get(item.severity, "⚪")
                lines.append(f"| L{item.line} | {item.type} | {severity_icon} {item.severity} | {item.message} | {item.score} |")
            lines.append("")

        return "\n".join(lines)

    @staticmethod
    def to_html(report: DebtReport) -> str:
        grade_color = {"A": "#00c853", "B": "#ffd600", "C": "#ff9100", "D": "#ff3d00", "F": "#b71c1c"}
        color = grade_color.get(report.grade, "#757575")

        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>Tech Debt Report</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }}
  .container {{ max-width: 1000px; margin: 0 auto; background: white; border-radius: 8px; padding: 30px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }}
  h1 {{ color: #333; }}
  .score {{ font-size: 48px; font-weight: bold; color: {color}; }}
  .grade {{ display: inline-block; padding: 4px 16px; border-radius: 4px; background: {color}; color: white; font-weight: bold; font-size: 24px; }}
  table {{ width: 100%; border-collapse: collapse; margin: 10px 0; }}
  th, td {{ padding: 8px 12px; text-align: left; border-bottom: 1px solid #eee; }}
  th {{ background: #fafafa; }}
  .critical {{ color: #d32f2f; font-weight: bold; }}
  .high {{ color: #f57c00; }}
  .medium {{ color: #fbc02d; }}
  .low {{ color: #388e3c; }}
  .file-section {{ margin: 20px 0; padding: 15px; background: #fafafa; border-radius: 6px; }}
  .summary-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; margin: 15px 0; }}
  .summary-card {{ padding: 15px; background: #f0f0f0; border-radius: 6px; text-align: center; }}
  .summary-card .num {{ font-size: 28px; font-weight: bold; color: #333; }}
  .summary-card .label {{ font-size: 12px; color: #666; }}
</style>
</head>
<body>
<div class="container">
  <h1>📊 Tech Debt Calculator</h1>
  <p>项目: <code>{report.project_path}</code></p>
  <p>生成时间: {report.generated_at}</p>

  <div class="summary-grid">
    <div class="summary-card">
      <div class="num score">{report.total_score}</div>
      <div class="label">债务评分 (0-100)</div>
    </div>
    <div class="summary-card">
      <div class="num"><span class="grade">{report.grade}</span></div>
      <div class="label">评级</div>
    </div>
    <div class="summary-card">
      <div class="num">{report.total_issues}</div>
      <div class="label">总问题数</div>
    </div>
    <div class="summary-card">
      <div class="num">{report.summary['total_lines']}</div>
      <div class="label">总代码行数</div>
    </div>
  </div>

  <h2>统计明细</h2>
  <table>
    <tr><th>指标</th><th>数值</th></tr>
    <tr><td>分析文件数</td><td>{report.summary['files_analyzed']}</td></tr>
    <tr><td>复杂度问题</td><td>{report.summary['complexity_issues']}</td></tr>
    <tr><td>TODO/FIXME</td><td>{report.summary['todo_issues']}</td></tr>
    <tr><td>代码重复</td><td>{report.summary['duplication_issues']}</td></tr>
    <tr><td>过度嵌套</td><td>{report.summary['nesting_issues']}</td></tr>
    <tr><td>大函数</td><td>{report.summary['large_func_issues']}</td></tr>
    <tr><td>大文件</td><td>{report.summary['large_file_issues']}</td></tr>
    <tr class="critical"><td>严重问题</td><td>{report.summary['critical_count']}</td></tr>
    <tr class="high"><td>高危问题</td><td>{report.summary['high_count']}</td></tr>
  </table>

  <h2>问题详情（按评分排序）</h2>
"""

        for fd in sorted(report.files, key=lambda x: x.total_score, reverse=True):
            if not fd.items:
                continue
            html += f'  <div class="file-section">\n'
            html += f'    <h3>📄 {fd.file} <span style="font-size:14px;color:#666">（评分: {fd.total_score}/100，{fd.lines} 行）</span></h3>\n'
            html += f'    <table>\n'
            html += f'      <tr><th>行号</th><th>类型</th><th>严重度</th><th>说明</th><th>扣分</th></tr>\n'
            for item in sorted(fd.items, key=lambda x: x.score, reverse=True):
                cls = item.severity
                html += f'      <tr class="{cls}"><td>L{item.line}</td><td>{item.type}</td><td>{item.severity}</td><td>{item.message}</td><td>{item.score}</td></tr>\n'
            html += f'    </table>\n'
            html += f'  </div>\n'

        html += """</div>
</body>
</html>"""
        return html


# ============================
# CLI 入口
# ============================

def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="Tech Debt Calculator - 技术债务量化分析工具"
    )
    parser.add_argument("path", nargs="?", default=".", help="项目路径（默认当前目录）")
    parser.add_argument("--format", "-f", choices=["text", "json", "markdown", "html"],
                        default="text", help="输出格式")
    parser.add_argument("--output", "-o", help="输出文件路径（不指定则输出到终端）")
    parser.add_argument("--max-file-lines", type=int, default=500, help="大文件阈值（行）")
    parser.add_argument("--max-func-lines", type=int, default=50, help="大函数阈值（行）")
    parser.add_argument("--max-nesting", type=int, default=4, help="最大嵌套深度")
    parser.add_argument("--exclude", nargs="+", help="额外排除的目录名")
    args = parser.parse_args()

    exclude_dirs = ['node_modules', '.git', '__pycache__', '.venv', 'venv', 'dist', 'build']
    if args.exclude:
        exclude_dirs.extend(args.exclude)

    calculator = TechDebtCalculator(
        project_path=args.path,
        exclude_dirs=exclude_dirs,
        max_file_lines=args.max_file_lines,
        max_func_lines=args.max_func_lines,
        max_nesting_depth=args.max_nesting,
    )

    print(f"🔍 正在扫描项目: {args.path}")
    report = calculator.scan()
    print(f"✅ 扫描完成！共分析 {report.summary['files_analyzed']} 个文件，发现 {report.total_issues} 个问题")
    print(f"📊 债务评分: {report.total_score}/100，评级: {report.grade}")
    print()

    fmt = args.format.lower()
    if fmt == "json":
        output = ReportFormatter.to_json(report)
    elif fmt == "markdown":
        output = ReportFormatter.to_markdown(report)
    elif fmt == "html":
        output = ReportFormatter.to_html(report)
    else:
        output = ReportFormatter.to_text(report)

    if args.output:
        Path(args.output).write_text(output, encoding='utf-8')
        print(f"📄 报告已保存至: {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()
