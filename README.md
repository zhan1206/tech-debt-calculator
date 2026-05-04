# 📊 Tech Debt Calculator

Quantify your technical debt with a single number. Analyze code complexity, TODOs, duplication, nesting depth, and large files — then get a 0-100 debt score and actionable report.

## ✨ Features

- **Cyclomatic Complexity** — Accurate Python analysis via AST; keyword-based for JS/TS/Go/Rust/Java and more
- **TODO/FIXME Detection** — Finds TODO/FIXME/XXX/HACK/BUG comments and flags them as actionable items
- **Code Duplication** — Cross-file similarity detection + in-file duplicate block detection
- **Nesting Depth** — Flags excessive indentation/nesting (default: 4 levels)
- **Large Function/File** — Detects functions > 50 lines and files > 500 lines
- **0-100 Debt Score** — Weighted scoring with grade (A/B/C/D/F)
- **Multiple Output Formats** — Text, JSON, Markdown, HTML

## 🚀 Quick Start

```bash
# Analyze current directory
python scripts/tech_debt_calculator.py .

# Analyze a specific project
python scripts/tech_debt_calculator.py /path/to/project

# Output as JSON
python scripts/tech_debt_calculator.py . --format json -o report.json

# Output as Markdown
python scripts/tech_debt_calculator.py . --format markdown -o report.md

# Output as HTML (great for CI)
python scripts/tech_debt_calculator.py . --format html -o report.html

# Custom thresholds
python scripts/tech_debt_calculator.py . \
  --max-file-lines 300 \
  --max-func-lines 30 \
  --max-nesting 3
```

## 📈 Debt Score & Grade

| Score | Grade | Meaning |
|-------|-------|---------|
| 0-10 | A | ✅ Healthy — minimal debt |
| 11-25 | B | 🟡 Good — minor issues |
| 26-50 | C | ⚠️ Attention needed — plan refactoring |
| 51-75 | D | 🔴 Serious — refactoring urgent |
| 76-100 | F | 💀 Critical — technical bankruptcy |

## 🔍 Analysis Dimensions

| Dimension | Detection | Scoring |
|-----------|------------|----------|
| Complexity | Function branch complexity | 5-15 pts/function |
| TODO/FIXME | Actionable comments | 1-3 pts/item |
| Duplication | Cross-file (>85%) + in-file blocks | 4-12 pts |
| Nesting | Indentation > 4 levels | 5-10 pts/location |
| Large Function | > 50 lines (default) | 4-8 pts/function |
| Large File | > 500 lines (default) | 4-8 pts/file |

## 🛠️ Supported Languages

| Language | Complexity Analysis |
|----------|-------------------|
| Python (.py) | ✅ AST-accurate |
| JavaScript/TypeScript | ✅ Keyword-based |
| Go / Rust / Java / C / C++ | ✅ Keyword-based |
| Ruby / PHP / Swift / Kotlin / C# | ✅ Keyword-based |

## 📄 Sample Output (Text)

```
============================================================
📊 Tech Debt Calculator - Technical Debt Analysis Report
============================================================
Project Path: /path/to/your/project
Generated At: 2026-05-04T10:30:00

🎯 Debt Score: 42/100
📈 Grade: C  ⚠️ Needs Attention

--- Summary ---
Files Analyzed:  37
Total Lines:      4821
Total Issues:     89
  - Complexity:   12
  - TODO/FIXME:  23
  - Duplication:  5
  - Nesting:      8
  - Large Func:   15
  - Large File:   3
  - Critical:     2
  - High:         18

--- Issues by File ---
📄 src/api.py（评分: 35/100，312 行）
  🔴 L45 [complexity] 函数 `process_request` 圈复杂度 = 18（建议 < 10）
  🟡 L120 [todo] TODO: 需要添加错误处理
  🟠 L200 [nesting] 嵌套深度 = 5（建议 ≤ 4）
```

## ⚙️ CI Integration

```yaml
# .github/workflows/tech-debt.yml
name: Tech Debt Check

on: [push, pull_request]

jobs:
  debt-check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      - name: Run Tech Debt Calculator
        run: |
          python scripts/tech_debt_calculator.py . --format json -o debt.json
          python scripts/tech_debt_calculator.py . --format html -o debt.html
      - name: Upload Report
        uses: actions/upload-artifact@v3
        with:
          name: tech-debt-report
          path: debt.html
```

## 📦 Installation

No dependencies required! Just download `scripts/tech_debt_calculator.py` and run with Python 3.8+.

```bash
# Optionally clone the repo
git clone https://github.com/zhan1206/tech-debt-calculator.git
cd tech-debt-calculator
python scripts/tech_debt_calculator.py your-project/
```

## 🤝 Using with WorkBuddy

This project includes a `SKILL.md` that WorkBuddy can load as a skill. Once loaded, you can simply say:

> "Analyze the tech debt of my project"

and WorkBuddy will run the calculator and interpret the results for you.

## 📁 Project Structure

```
tech-debt-calculator/
├── scripts/
│   └── tech_debt_calculator.py   # Main script
├── examples/
│   └── example_usage.py           # Usage examples
├── references/
│   └── technical-reference.md     # Technical details
├── SKILL.md                       # WorkBuddy skill definition
├── README.md
└── README_zh.md
```

## 🪪 License

MIT

## 🙋 FAQ

**Q: Why is my score so high?**
A: Start by fixing critical/high severity issues first. Functions with complexity > 15 should be refactored immediately.

**Q: Can I adjust the scoring weights?**
A: Currently via `--max-*` parameters. Scoring weights are in the source code and can be customized.

**Q: Does it scan my entire git history?**
A: No, it scans the current working tree only. For historical analysis, pair with `git log` scripting.
