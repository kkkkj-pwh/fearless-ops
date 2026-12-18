# FearlessOps — Project Specification

> **Cloud9 × JetBrains Hackathon (Track 2: LoL 宏观侦察与 BP 管理)**
> 零表格痛点的 League of Legends 宏观侦察 + BO5 全局 BP（Fearless Draft）推演沙盘。

---

## 1. 产品定位与核心价值

**FearlessOps** 是面向 League of Legends 职业战队教练组与分析师的 **BO5 全局 BP（Fearless Draft）沙盘与宏观侦察工作台**。

- **零配置一键体验**：顶部提供 `"Instant Demo: Cloud9 vs. FlyQuest (BO5 Game 3)"` 一键演示入口，**免登录、免 API Key**，直接加载预置的两队 BO5 前两局已选英雄、选手英雄池、宏观侦察报告与 Game 3 BP 推演现场。
- **解决痛点**：告别传统 Excel / 多标签网页切换的低效备赛流程，将「对手 0–15 分钟宏观倾向」「全局 BP 英雄锁定」「选手英雄池枯竭预警」「当前局胜率增益 vs 跨局池子压迫（Fearless Tax）」统一到同一交互工作台。

---

## 2. 核心功能模块

### 2.1 对手宏观侦察卡（Macro Scouting Card）
聚焦 0–15 分钟对线与资源节奏核心指标：
- **巢虫 vs 小龙优先级（Voidgrubs vs. Dragons Priority）**：前 15 分钟巢虫控率与小龙控率对比及倾向标签。
- **15 分钟经济差（GD@15）**：场均 15 分钟团队经济差及分路经济差。
- **一血率（First Blood %）**：团队一血获取率及前期入侵/游走频率。
- **三路资源倾斜度（Lane Resource Allocation）**：Top / Mid / Bot 三路打野靠近率、经济占比（Gold%）与镀层/先锋倾斜分布。
- **3 条带具体数字的反制结论（Actionable Counter Takeaways）**：基于对手数据自动提炼 3 条可直接用于赛前 BP 与 1 级/6 分钟战术布置的量化结论。

### 2.2 BO5 全局 BP 状态机（Fearless Draft State Machine）
- **标准职业 BP 顺序（20 步）**：
  - `Ban1`（6 步）：B1 → R1 → B2 → R2 → B3 → R3
  - `Pick1`（6 步）：B1 → R1 → R2 → B2 → B3 → R3
  - `Ban2`（4 步）：R4 → B4 → R5 → B5
  - `Pick2`（4 步）：R4 → B4 → B5 → R5
- **全局锁定规则（Fearless Lock）**：第 $k$ 局（$k \in \{1..5\}$）开始时，前 $k-1$ 局双方已选用的 $10 \times (k-1)$ 个英雄自动进入全局锁定池（`fearless_locked`），本局 Ban/Pick 均不可重复选择。
- **交互控制**：支持 **撤销（Undo）**、**换边（Swap Sides）**、**切局（Switch Game 1–5）**、**重置当前局（Reset Game）**。

### 2.3 英雄池衰减雷达与预警（Champion Pool Depletion Radar & Alerts）
- 追踪 BO5 进行中 10 名首发选手在各自职责分路（`top` / `jng` / `mid` / `bot` / `sup`）上的可用英雄池。
- **预警阈值**：当某位选手在对应分路中，剔除当前局已 Ban/Pick 与全局锁定英雄后，剩余高熟练度（`mastery_score >= 0.70`）英雄数量 **`<= 2`** 时，立即触发 **`Pool Depletion Alert`**（分级：`warning` 当剩余 2 个，`critical` 当剩余 `<= 1` 个）。

### 2.4 双轴推荐引擎（Dual-Axis Recommendation Engine）
在 BP 的每一步（Pick 或 Ban），为当前行动方推荐 Top-N 候选英雄，综合两项正交指标：
1. **`current_win_delta`**（当前局胜率增益）：基于轻量化 ML 模型 / 阵容协同与克制评分（伤害结构 AP/AD 平衡、开团/前排/控制覆盖、英雄基础胜率与选手熟练度）。
2. **`fearless_tax`**（跨局池子压迫值）：衡量本手选择或禁用对后续 BO5 局次中双方英雄池深度的战略压迫价值（逼迫对手触发 Pool Depletion 或保护己方稀缺体系）。
- **可调权重**：支持通过参数 `alpha`（`0.0 ~ 1.0`，默认 `0.6`）动态调节综合得分：
  $$\text{composite\_score} = \alpha \cdot \text{current\_win\_delta\_norm} + (1 - \alpha) \cdot \text{fearless\_tax\_norm}$$
- **可解释性**：每条推荐附带 **2–3 条可读理由标签（Reason Tags）**，例如 `"补足 AP 伤害"`, `"压榨对手中单池 (剩 2 英雄)"`, `"强开团+前排协同"`。

### 2.5 一键导出赛前战术简报（Match Prep Brief）
- 一键生成结构化 Markdown / JSON 赛前简报，汇总：对阵双方、当前局次与选边、对手宏观侦察核心数据与 3 条反制结论、BO5 全局锁定清单、当前高危英雄池预警，以及推荐的 1–3 手优先策略。

---

## 3. 技术栈

| 层级 | 技术选型 |
| :--- | :--- |
| **后端 API** | Python 3.13, FastAPI, Uvicorn, Pydantic v2 |
| **数据与模型** | Pandas, scikit-learn, LightGBM, httpx |
| **测试框架** | pytest, FastAPI TestClient |
| **静态英雄数据** | Riot Data Dragon API (`ddragon.leagueoflegends.com`) |
| **职业比赛数据** | Oracle's Elixir CSV（可选本地落盘 `data/raw/`）+ 内置高保真 LCS/Pro 演示数据集（零外部依赖即开即用） |
| **前端（阶段二）** | React + TypeScript + Vite + Tailwind CSS |

---

## 4. 目录结构

```text
fearless-ops/
├── docs/
│   └── SPEC.md                  # 项目规格与数据契约
├── WORKFLOW_LOG.md              # JetBrains AI / 开发工作流日志
├── .gitignore
├── data/
│   └── raw/                     # 原始比赛 CSV（不入库）
├── backend/
│   ├── scripts/
│   │   ├── fetch_ddragon.py     # 拉取 Riot Data Dragon 英雄静态数据
│   │   └── build_dataset.py     # 构建战队宏观、选手池与演示对局数据集
│   ├── data/
│   │   └── processed/           # 清洗后的 JSON 数据产物
│   │       ├── champions.json
│   │       ├── teams.json
│   │       ├── scouting.json
│   │       ├── players.json
│   │       └── demo_series.json
│   ├── app/
│   │   ├── main.py              # FastAPI 入口与路由注册
│   │   ├── schemas.py           # Pydantic 请求/响应模型与数据契约
│   │   ├── services/
│   │   │   ├── data_store.py    # 处理后数据加载与缓存
│   │   │   ├── scouting.py      # 宏观侦察服务
│   │   │   ├── draft_engine.py  # BO5 Fearless Draft 状态机与池子预警
│   │   │   ├── recommender.py   # 双轴推荐引擎
│   │   │   └── brief.py         # 赛前战术简报导出
│   │   └── models/
│   │       └── win_model.py     # 轻量胜率与阵容评分模型
│   ├── tests/
│   │   └── test_api.py          # API 与状态机自动化测试
│   └── requirements.txt
└── frontend/                    # 阶段二前端工作台
```

---

## 5. 数据契约（Data Contracts）

### 5.1 英雄静态数据 (`backend/data/processed/champions.json`)
每条记录严格包含：
```json
{
  "id": "Rell",
  "name": "Rell",
  "roles": ["sup", "jng"],
  "tags": ["Engage", "Frontline", "CC"],
  "damage_type": "AP",
  "icon_url": "https://ddragon.leagueoflegends.com/cdn/{ver}/img/champion/Rell.png",
  "base_win_rate": 0.514
}
```
- `roles`：枚举值子集 `["top", "jng", "mid", "bot", "sup"]`
- `damage_type`：`"AD"` | `"AP"` | `"Mixed"`
- `base_win_rate`：`0.45 ~ 0.55` 区间浮点数

### 5.2 选手英雄池 (`backend/data/processed/players.json`)
```json
{
  "player_id": "c9_blaber",
  "name": "Blaber",
  "team_id": "C9",
  "role": "jng",
  "champion_pool": [
    {
      "champion_id": "Viego",
      "games": 14,
      "win_rate": 0.714,
      "mastery_score": 0.88
    }
  ]
}
```
- `mastery_score`：`0.0 ~ 1.0`，`>= 0.70` 视为高熟练度英雄。

### 5.3 战队宏观侦察 (`backend/data/processed/scouting.json`)
```json
{
  "team_id": "FLY",
  "team_name": "FlyQuest",
  "sample_games": 32,
  "metrics_0_15": {
    "voidgrubs_rate": 0.68,
    "dragons_rate": 0.44,
    "objective_priority": "Voidgrubs-Heavy",
    "gd15": 1140,
    "first_blood_rate": 0.625,
    "lane_resource_tilt": {
      "top": 0.38,
      "mid": 0.34,
      "bot": 0.28
    }
  },
  "counter_takeaways": [
    "..."
  ]
}
```

### 5.4 核心 API 端点（阶段一底座）

| Method | Path | 说明 |
| :--- | :--- | :--- |
| `GET` | `/api/health` | 健康检查与数据加载状态 |
| `GET` | `/api/champions` | 获取全量英雄数据（支持 `role` / `search` 过滤） |
| `GET` | `/api/teams` | 获取战队列表与选手阵容 |
| `GET` | `/api/scouting/{team_id}` | 获取指定战队的 0–15 分钟宏观侦察卡与反制结论 |
| `GET` | `/api/demo/instant` | 一键加载 `Instant Demo: Cloud9 vs. FlyQuest (BO5 Game 3)` 完整状态 |
| `POST` | `/api/draft/evaluate` | 校验并计算 BO5 全局 BP 状态机、全局锁定池与英雄池衰减预警 |
| `POST` | `/api/draft/recommend` | 双轴推荐引擎（`current_win_delta` + `fearless_tax` + 可调权重 + 理由标签） |
| `POST` | `/api/brief/export` | 一键导出赛前战术简报（Markdown + 结构化摘要） |
