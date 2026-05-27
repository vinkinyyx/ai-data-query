# 📊 AI数据分析助手

**让业务人员用自然语言查数据，5分钟内得到可视化结果**

---

## 🎯 产品定位

| 维度 | 说明 |
|------|------|
| **目标用户** | 业务人员、部门主管、管理层 |
| **核心价值** | 不用学SQL，直接问问题拿数据 |
| **使用场景** | 销售/运营/财务/HR日常数据查询 |

---

## 🚀 快速启动

### 1. 克隆项目

```bash
git clone <your-repo-url>
cd ai-data-assistant
```

### 2. 安装依赖

```bash
pip install streamlit pandas
```

### 3. 配置API Key

项目支持两种模式：

**方式A：设置环境变量（推荐）**
```bash
# Linux/Mac
export DEEPSEEK_API_KEY="your-api-key-here"

# Windows
set DEEPSEEK_API_KEY=your-api-key-here
```

**方式B：直接运行（规则引擎模式，无需API Key）**
```bash
# 不设置DEEPSEEK_API_KEY时，使用内置规则引擎
```

### 4. 启动应用

```bash
cd app
streamlit run app.py --server.port 8503
```

然后打开浏览器访问 **http://localhost:8503**

---

## 💡 使用示例

在输入框中尝试以下查询：

| 示例查询 | 说明 |
|---------|------|
| 我的客户有哪些 | 查看客户列表 |
| 客户0001的订单 | 查看指定客户的订单 |
| 本月销售额多少 | 本月销售汇总 |
| 华东本月回款 | 指定区域回款情况 |
| 家居分类产品上海仓库存 | 品类+仓库+库存组合查询 |
| 产品001的库存 | 指定产品库存 |
| 本月目标完成率 | 销售目标完成情况 |

---

## 📁 项目结构

```
ai-data-assistant/
├── app/
│   ├── app.py          # Streamlit主应用
│   └── nl2sql.py       # NL2SQL解析引擎
├── data/               # 测试数据文件
├── .gitignore          # Git忽略配置
├── README.md           # 本文件
└── requirements.txt    # 依赖列表
```

---

## 🔧 技术架构

```
用户输入自然语言
    ↓
NL2SQL解析引擎
    ↓
┌─────────────────┐
│  DeepSeek API   │ ← 可选，需要设置API Key
│  规则引擎       │ ← 内置，无需配置
└─────────────────┘
    ↓
数据查询（Pandas）
    ↓
可视化输出 + 数据导出
```

---

## 📊 支持的数据类型

| 类型 | 说明 |
|------|------|
| 客户（customers） | 500条客户记录 |
| 产品（products） | 280种产品 |
| 订单（orders） | 53,731条订单 |
| 回款（payments） | 65,843条回款记录 |
| 库存（inventory） | 3,360条库存记录 |
| 返利（rebates） | 500条返利记录 |
| 工单（support_tickets） | 800条客服工单 |
| 目标（sales_targets） | 销售目标数据 |

---

## 🔐 隐私说明

- 所有数据均为**模拟数据**，不涉及真实业务信息
- API Key通过环境变量读取，不硬编码在代码中
- CSV数据文件已加入.gitignore，不会被提交到GitHub

---

## 📅 后续迭代计划

- [ ] 接入真实数据库（MySQL/PostgreSQL）
- [ ] 增加多轮对话支持
- [ ] 增加自然语言结果解读
- [ ] 增加数据导出和分享功能
- [ ] 移动端适配优化

---

## 📄 License

MIT License