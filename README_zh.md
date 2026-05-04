# 📊 Tech Debt Calculator（技术债务计算器）

用一个数字量化你的技术债务。分析代码复杂度、TODO、重复代码、嵌套深度、大函数/大文件，输出 0-100 债务评分和详细报告。

## ✨ 功能特性

- **圈复杂度分析** — Python 使用 AST 精确计算；JS/TS/Go/Rust/Java 等使用关键字统计
- **TODO/FIXME 检测** — 识别 TODO/FIXME/XXX/HACK/BUG 注释并标记为可操作项
- **代码重复检测** — 跨文件相似度检测 + 文件内重复块检测
- **嵌套深度检测** — 标记过度缩进/嵌套（默认 4 层）
- **大函数/大文件检测** — 检测超过 50 行的函数和超过 500 行的文件
- **0-100 债务评分** — 加权评分 + 等级（A/B/C/D/F）
- **多格式输出** — Text、JSON、Markdown、HTML

## 🚀 快速开始

```bash
# 分析当前目录
python scripts/tech_debt_calculator.py .

# 分析指定项目
python scripts/tech_debt_calculator.py /path/to/project

# 输出 JSON 格式
python scripts/tech_debt_calculator.py . --format json -o report.json

# 输出 Markdown 报告
python scripts/tech_debt_calculator.py . --format markdown -o report.md

# 输出 HTML 报告（适合 CI）
python scripts/tech_debt_calculator.py . --format html -o report.html

# 自定义阈值
python scripts/tech_debt_calculator.py . \
  --max-file-lines 300 \
  --max-func-lines 30 \
  --max-nesting 3
```

## 📈 债务评分与等级

| 评分 | 等级 | 含义 |
|------|------|------|
| 0-10 | A | ✅ 健康 — 债务极低 |
| 11-25 | B | 🟡 良好 — 少量问题 |
| 26-50 | C | ⚠️ 需关注 — 建议计划重构 |
| 51-75 | D | 🔴 严重 — 急需重构 |
| 76-100 | F | 💀 极严重 — 技术破产 |

## 🔍 分析维度

| 维度 | 检测内容 | 扣分规则 |
|------|----------|----------|
| 圈复杂度 | 函数分支复杂度 | 5-15 分/函数 |
| TODO/FIXME | 可操作注释 | 1-3 分/处 |
| 代码重复 | 跨文件（>85%）+ 文件内重复块 | 4-12 分 |
| 嵌套深度 | 缩进 > 4 层 | 5-10 分/处 |
| 大函数 | > 50 行（默认） | 4-8 分/函数 |
| 大文件 | > 500 行（默认） | 4-8 分/文件 |

## 🛠️ 支持语言

| 语言 | 复杂度分析方式 |
|------|----------------|
| Python (.py) | ✅ AST 精确分析 |
| JavaScript/TypeScript | ✅ 关键字统计 |
| Go / Rust / Java / C / C++ | ✅ 关键字统计 |
| Ruby / PHP / Swift / Kotlin / C# | ✅ 关键字统计 |

## 📄 示例输出（文本格式）

```
============================================================
📊 Tech Debt Calculator - 技术债务分析报告
============================================================
项目路径: /path/to/your/project
生成时间: 2026-05-04T10:30:00

🎯 债务评分: 42/100
📈 评级: C  ⚠️ 需关注

--- 统计摘要 ---
分析文件数:  37
总代码行数:  4821
总问题数:    89
  - 复杂度问题:  12
  - TODO/FIXME:  23
  - 代码重复:     5
  - 过度嵌套:     8
  - 大函数:       15
  - 大文件:       3
  - 严重问题:     2
  - 高危问题:     18

--- 问题详情（按文件） ---
📄 src/api.py（评分: 35/100，312 行）
  🔴 L45 [complexity] 函数 `process_request` 圈复杂度 = 18（建议 < 10）
  🟡 L120 [todo] TODO: 需要添加错误处理
  🟠 L200 [nesting] 嵌套深度 = 5（建议 ≤ 4）
```

## ⚙️ CI 集成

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
      - name: 运行技术债务分析
        run: |
          python scripts/tech_debt_calculator.py . --format json -o debt.json
          python scripts/tech_debt_calculator.py . --format html -o debt.html
      - name: 上传报告
        uses: actions/upload-artifact@v3
        with:
          name: tech-debt-report
          path: debt.html
```

## 📦 安装

无需任何依赖！只需下载 `scripts/tech_debt_calculator.py`，使用 Python 3.8+ 直接运行。

```bash
# 或者克隆仓库
git clone https://github.com/zhan1206/tech-debt-calculator.git
cd tech-debt-calculator
python scripts/tech_debt_calculator.py your-project/
```

## 🤝 与 WorkBuddy 配合使用

本项目包含 `SKILL.md`，WorkBuddy 可直接加载为技能。加载后，只需说：

> "分析一下我的项目的技术债务"

WorkBuddy 就会运行分析器并为你解读结果。

## 📁 项目结构

```
tech-debt-calculator/
├── scripts/
│   └── tech_debt_calculator.py   # 主脚本
├── examples/
│   └── example_usage.py           # 使用示例
├── references/
│   └── technical-reference.md     # 技术参考
├── SKILL.md                        # WorkBuddy 技能定义
├── README.md
└── README_zh.md
```

## 🪪 许可证

MIT

## 🙋 常见问题

**Q: 为什么我的评分这么高？**
A: 优先修复 critical/high 严重度问题。圈复杂度 > 15 的函数应立即重构。

**Q: 我可以调整评分权重吗？**
A: 目前可通过 `--max-*` 参数调整。评分权重在源代码中，可以自定义。

**Q: 它会扫描整个 git 历史吗？**
A: 不会，只扫描当前工作目录。如需历史分析，可配合 `git log` 脚本使用。
