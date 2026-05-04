---
name: tech-debt-calculator
description: >
  技术债务量化分析工具。分析代码复杂度、TODO/FIXME、重复代码、嵌套深度、大函数/大文件，
  输出 0-100 债务评分和多格式报告（Text/JSON/Markdown/HTML）。
  适用于技术债务评估、代码质量审计、重构优先级排序、PR 代码质量检查。
  触发词：技术债务、代码质量、债务评分、复杂度分析、重复代码检测、代码审计、tech debt。
---

# Tech Debt Calculator

量化技术债务，输出 0-100 评分和详细报告。

## 快速使用

```bash
# 分析当前目录
python scripts/tech_debt_calculator.py .

# 指定项目路径
python scripts/tech_debt_calculator.py /path/to/project

# 输出 JSON 格式
python scripts/tech_debt_calculator.py . --format json -o report.json

# 输出 Markdown 报告
python scripts/tech_debt_calculator.py . --format markdown -o report.md

# 输出 HTML 报告（可嵌入 CI）
python scripts/tech_debt_calculator.py . --format html -o report.html

# 自定义阈值
python scripts/tech_debt_calculator.py . --max-file-lines 300 --max-func-lines 30 --max-nesting 3
```

## 分析维度

| 维度 | 检测内容 | 扣分规则 |
|------|----------|----------|
| 圈复杂度 | 函数分支复杂度（Python 用 AST 精确计算，其他语言用关键字统计） | 5-15 分/函数 |
| TODO/FIXME | TODO/FIXME/XXX/HACK/BUG 注释 | 1-3 分/处 |
| 代码重复 | 跨文件重复度 ≥ 85%，文件内重复块 ≥ 6 行 | 4-12 分 |
| 嵌套深度 | 缩进/括号嵌套超过阈值（默认 4 层） | 5-10 分/处 |
| 大函数 | 函数超过阈值（默认 50 行） | 4-8 分/函数 |
| 大文件 | 文件超过阈值（默认 500 行） | 4-8 分/文件 |

## 债务评级

| 评分 | 评级 | 含义 |
|------|------|------|
| 0-10 | A | ✅ 健康，债务极低 |
| 11-25 | B | 🟡 良好，少量债务 |
| 26-50 | C | ⚠️ 需关注，建议重构 |
| 51-75 | D | 🔴 严重，急需重构 |
| 76-100 | F | 💀 极严重，技术破产 |

## 支持语言

- **Python**：AST 精确分析圈复杂度
- **JavaScript/TypeScript**：关键字统计复杂度
- **Go/Rust/Java/C/C++/Ruby/PHP/Swift/Kotlin/C#**：通用模式分析

## 参数说明

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `path` | `.` | 项目路径 |
| `--format` | `text` | 输出格式：text/json/markdown/html |
| `--output` | 终端 | 输出文件路径 |
| `--max-file-lines` | 500 | 大文件行数阈值 |
| `--max-func-lines` | 50 | 大函数行数阈值 |
| `--max-nesting` | 4 | 最大嵌套深度 |
| `--exclude` | node_modules 等 | 额外排除目录 |

## CI 集成示例

```yaml
# .github/workflows/tech-debt.yml
- name: Tech Debt Check
  run: |
    python scripts/tech_debt_calculator.py . --format json -o debt.json
    python scripts/tech_debt_calculator.py . --format html -o debt.html

- name: Upload Debt Report
  uses: actions/upload-artifact@v3
  with:
    name: tech-debt-report
    path: debt.html
```

## 解读报告

1. **优先处理 critical/high 严重度问题**
2. **圈复杂度 > 15 的函数必须重构**
3. **重复度 > 95% 的文件建议立即合并**
4. **债务评分 > 50 的项目建议暂停新功能、专注还债**
