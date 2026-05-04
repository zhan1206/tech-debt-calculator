# Tech Debt Calculator - 技术参考文档

## 架构设计

### 核心类关系

```
TechDebtCalculator（主入口）
    ├── ComplexityAnalyzer    # 圈复杂度分析
    ├── TodoAnalyzer          # TODO/FIXME 检测
    ├── DuplicationAnalyzer   # 代码重复检测
    ├── NestingAnalyzer       # 嵌套深度检测
    ├── SizeAnalyzer          # 大函数/大文件检测
    └── ReportFormatter      # 报告格式化输出

数据模型:
DebtItem   → 单个债务项
FileDebt   → 单文件债务汇总
DebtReport  → 完整项目债务报告
```

## 评分算法

### 总分计算

```
文件评分 = min(100, Σ 该项扣分)
项目总分 = min(100, mean(所有文件评分))
```

### 扣分项权重

| 问题类型 | 严重度 | 扣分 | 触发条件 |
|----------|--------|------|----------|
| complexity | critical | 15 | 圈复杂度 ≥ 15 |
| complexity | high | 10 | 圈复杂度 10-14 |
| complexity | medium | 5 | 圈复杂度 5-9 |
| todo | medium | 3 | FIXME/BUG/XXX |
| todo | low | 1 | TODO/HACK |
| duplication | high | 12 | 重复度 ≥ 95% |
| duplication | medium | 6 | 重复度 85-94% |
| duplication | medium | 4 | 文件内重复块 |
| nesting | high | 10 | 嵌套深度 > 6 |
| nesting | medium | 5 | 嵌套深度 5-6 |
| large_func | high | 8 | 函数 > 100 行 |
| large_func | medium | 4 | 函数 51-100 行 |
| large_file | high | 8 | 文件 > 1000 行 |
| large_file | medium | 4 | 文件 501-1000 行 |

## 圈复杂度计算

### Python（AST 精确计算）

使用 `ast` 模块遍历函数节点，统计：
- 基础复杂度 = 1
- `if/elif` → +1
- `for/while` → +1
- `except` → +1
- `with` → +1
- `assert` → +1
- `BoolOp` (and/or) → 操作数 -1

### 通用语言（关键字统计）

适用于 JS/TS/Go/Rust/Java 等：
- 统计关键字：`if/else if/for/while/catch/switch/case/&&/||`
- 以函数体为单位累加
- 结果为近似值（不如 AST 精确）

## 代码重复检测

### 跨文件重复

1. 对两个文件的所有非空非注释行计算 MD5 指纹
2. 计算 Jaccard 相似度：
   ```
   similarity = |set1 ∩ set2| / |set1 ∪ set2|
   ```
3. 相似度 ≥ 85% 则报告

### 文件内重复

1. 滑动窗口（默认 6 行）计算块指纹
2. 同一文件内相同指纹的块视为重复

## 嵌套深度检测

### Python

使用缩进级别判断：
```
depth = (行首空白字符数) / 4
```

### 其他语言

使用括号计数：
```
depth += count('{') + count('(') + count('[')
depth -= count('}') + count(')') + count(']')
```

## 支持的文件扩展名

默认包含：
`.py, .js, .ts, .jsx, .tsx, .go, .rs, .java, .c, .cpp, .h, .rb, .php, .swift, .kt, .cs`

可通过修改 `include_extensions` 参数自定义。

## 排除目录（默认）

`.git, node_modules, __pycache__, .venv, venv, dist, build, .next, target, vendor`

## 报告格式对比

| 格式 | 用途 | 特点 |
|------|------|------|
| text | 终端查看 | 简洁，适合快速检查 |
| json | 程序处理 | 结构化数据，可接入其他工具 |
| markdown | 文档/PR 评论 | 可读性好，支持 GitHub 渲染 |
| html | CI 报告/邮件 | 可视化，支持直接浏览器打开 |

## CI/CD 集成建议

### GitHub Actions

```yaml
- name: Tech Debt Check
  run: |
    python scripts/tech_debt_calculator.py . --format json -o debt.json
    SCORE=$(python -c "import json; print(json.load(open('debt.json'))['total_score'])")
    if [ "$SCORE" -gt 50 ]; then
      echo "::error::债务评分过高 ($SCORE/100)，请先重构！"
      exit 1
    fi
```

### 预提交钩子（pre-commit）

```bash
#!/bin/bash
# .git/hooks/pre-commit
python scripts/tech_debt_calculator.py . --format json -o /tmp/debt.json
SCORE=$(python -c "import json; print(json.load(open('/tmp/debt.json'))['total_score'])")
if [ "$SCORE" -gt 50 ]; then
  echo "❌ 债务评分 $SCORE/100 > 50，阻止提交！请先重构。"
  exit 1
fi
echo "✅ 债务评分 $SCORE/100，允许提交。"
```

## 性能参考

| 项目规模 | 文件数 | 扫描耗时（参考） |
|----------|--------|------------------|
| 小型 | < 50 | < 1s |
| 中型 | 50-500 | 1-5s |
| 大型 | 500-5000 | 5-30s |

> 注意：重复检测在文件数 > 500 时可能较慢（O(n²) 对比），建议大型项目分批分析。

## 局限性与未来改进

- [ ] 重复检测目前是 O(n²)，大型项目需优化（MinHash/LSH）
- [ ] 通用语言复杂度分析是近似值，建议接入 `tree-sitter`
- [ ] 暂无历史趋势跟踪（可配合 `debt.json` 历史文件实现）
- [ ] 支持更多语言（C#、Kotlin、Swift 的 AST 分析）
