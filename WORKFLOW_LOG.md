# FearlessOps — AI & Engineering Workflow Log

> 用于记录 Cloud9 × JetBrains Hackathon 期间的架构决策、AI 协作节点、数据管线验证与迭代里程碑。

| Timestamp | Phase | Actor / Tool | Task & Summary | Verification / Artifact |
| :--- | :--- | :--- | :--- | :--- |
| 2026-12-16 | Phase 1 | Antigravity | 创建 `docs/SPEC.md`、目录骨架、`.gitignore`、`backend/requirements.txt` 与 `.venv` 依赖安装 | `docs/SPEC.md`, `backend/requirements.txt` |
| 2026-12-16 | Phase 1 | Antigravity | 实现并运行 `fetch_ddragon.py`（拉取 Patch 16.24.1 全量 173 名英雄）与 `build_dataset.py`（4 战队/20 选手/宏观侦察/BO5 Game 3 演示数据） | `backend/data/processed/*.json` |
| 2026-12-16 | Phase 1 | Antigravity | 完成 FastAPI 底座（BO5 全局 BP 状态机、英雄池衰减预警、双轴推荐引擎、战术简报导出）并通过 `pytest` 全部 7 项集成测试 | `backend/app/`, `backend/tests/test_api.py` (7 passed) |
| 2026-12-16 | Phase 2 | Antigravity | 完成后端全英文适配与零中文断言校验；初始化 React 18 + TypeScript + Vite + Tailwind 电竞暗黑指挥台并通过 `npm run build` 与浏览器 E2E 全流程实测 | `frontend/`, `pytest` (7 passed), `vite build`, Browser E2E (4/4 PASS) |
| 2026-12-16 | Phase 3 | Antigravity | 升级三级英雄池警报体系并精准校准 Game 3 警报分布（3 CRITICAL · 3 WATCHLIST · 4 HEALTHY）；新增模型与数据透明度接口/弹窗、GRID 实时导入适配器及单服务生产打包配置（`Dockerfile`, `render.yaml`, `README.md`） | `pytest` (8 passed), `vite build`, Port 8000 Single-Service E2E (3/3 PASS) |
| 2026-12-16 | Phase 3.5 | Antigravity | 双分辨率（1440×900 / 1920×1080）UI/UX 视觉自检与精修：修复 Recharts 暗黑 Tooltip 对比度并新增条形图百分比标签、CRITICAL 选手置顶展示剩余绝活头像、升级自定义滚动条与电光蓝滑块、重构结构化 Tactical Brief 弹窗、新增轻量 Toast 与 `index.html` 防缓存头 | `pytest` (8 passed), `vite build`, Dual-Res E2E PASS (0 errors) |
| 2026-12-17 | Final Sprint | Antigravity | 根治 GRID 内存态幂等与单复数语法，补充 BO5 Game 5 40 锁定压测；生成 GCP `e2-micro` 精简依赖与一键部署包 (`0.19 MB`)；安装并拉起 PyCharm 2026.3.1 准备 Junie 录屏 | `pytest` (9 passed), `deploy/fearlessops-release.tar.gz`, PyCharm 2026.3.1 |
| 2026-12-18 | Phase 4 | JetBrains PyCharm + Junie | 为战术简报新增逐局 Blue/Red Fearless 锁定时间线，并验证 Instant Demo 的 20 名锁定英雄与全英文输出 | `pytest` (10 passed) |
| 2026-12-18 | v2.0 Step 1 | Antigravity | 接入官方真实 GRID 数据集（728 系列赛 / 1,697 局 / 21 战队 / 105 选手），训练按时间 80/20 切分的 `scikit-learn` 校准逻辑回归模型（Holdout ROC-AUC `0.6048`, 消融 `+0.0917`），挖掘 5 场真实 C9 BO5 后期场景并上线 `Live 0–15m Map Script` 与 `Audit Actual Pro Pick` 后端引擎 | `ingest_grid.py`, `train_win_model.py`, `pytest` (10 passed in 0.81s, 442 KB processed) |
| 2026-12-19 | v2.0 Complete | Antigravity | 实现 `Opponent Ghost Sparring Engine`（`ghost_sparring.py` + `POST /api/draft/ghost-move` + 3 项回归测试）并完成 FearlessOps v2.0 单屏电竞前端升级（40 锁定紧凑条、`Live 0–15m Map Script`、`Audit Pro Pick`、`Blue/Red Draft` 倾向、真实 Holdout 消融透明度面板），通过 `pytest` 13/13 与 1080p 浏览器全流程终验 | `pytest` (13 passed), `vite build`, 1080p E2E PASS, `deploy/fearlessops-release.tar.gz` |
| 2026-12-19 | v2.5 Step 1 | Antigravity | 升级三层防泄露消融模型（Baseline `0.5131` → Pure Draft `0.6048` → Full Pro + Rolling Elo `0.6386`）、B=100 Bootstrap 95% 置信区间（17.6 KB）、Log-Odds 胜率归因与 `POST /api/draft/verdict`；修复 `1440×900` 顶栏裁切并新增 30s 舞台计时、`Auto-Finish` 与 `Post-Draft Verdict` 弹窗 | `pytest` (15 passed), `vite build`, `1440×900` & `1920×1080` E2E PASS |
| 2026-12-19 | Phase 6 | JetBrains Air | Added GRID-weighted Checkmate Pinch and next-game cliff detection to draft evaluation, English tactical-brief alerts, and Game 4/Game 5 regressions | `.venv\Scripts\python.exe -m pytest backend/tests -v` (18 passed) |
| 2026-12-22 | Maintenance | JetBrains Junie | Prevented SPA file serving from escaping the frontend build directory, including via symlinks; added regression coverage. | `.venv/bin/python -m pytest backend/tests -v --basetemp=.pytest-junie-suite` (72 passed, 1 deprecation warning) |
