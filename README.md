# 安心保 · AI 保险顾问商城（hm-insurance）

> 基于 **FastAPI + LangChain/LangGraph + RAG + React** 的智能保险咨询与方案推荐系统。
> 用户可在前端浏览保险产品、与 AI 保险顾问多轮对话、查询保险条款、生成并保存保险组合方案；
> 后端以多 Agent 工作流编排意图识别、闲聊、产品推荐与条款问答，问答内容基于检索到的条款生成并附带来源引用。

---

## 一、项目简介

「安心保」是一个 AI 应用方向的全栈实践项目，模拟真实保险电商的咨询与推荐链路：

- **智能对话**：LLM 先识别用户意图，再分流到闲聊、保险推荐、理赔、转人工等不同工作流；
- **RAG 条款问答**：将保险条款 PDF 解析、切分、向量化后存入向量库，回答条款问题时先检索再生成，答案标注来源，避免模型编造条款；
- **工具调用（Tool Calling）**：保险顾问 Agent 通过工具查询候选产品、检索条款、在用户确认后保存推荐方案；
- **多轮会话**：对话状态由 Checkpointer 持久化到 PostgreSQL，支持中断（方案确认）后恢复、历史消息回看；
- **流式输出**：后端通过 SSE 将 AI 回复、引用来源、人机确认事件实时推送到前端。

### 技术栈速览

| 层次 | 技术 |
| --- | --- |
| 后端框架 | Python 3.14、FastAPI、Uvicorn、Pydantic v2、pydantic-settings |
| AI 编排 | LangChain 1.x、LangGraph（StateGraph 多 Agent 主/子图、Checkpointer、interrupt 人机确认） |
| 大模型 | DeepSeek Chat Model（结构化输出、工具调用） |
| RAG | MinerU（PDF 解析）、父子分块、Milvus（稠密 + BM25 稀疏混合检索）、Ollama qwen3-embedding:0.6b、阿里 gte-rerank-v2 重排 |
| 数据存储 | PostgreSQL 16、SQLAlchemy 2.0（async / asyncpg）、Milvus v3.0 |
| 后端服务 | structlog 日志、全局业务异常处理、连接池管理、lifespan 生命周期管理 |
| 前端 | React 18、TypeScript、Vite 6、Ant Design 5、原生 Fetch + SSE 流解析 |
| 部署 | Docker Compose（PostgreSQL / etcd / MinIO / Milvus / Attu）、Nginx 多阶段构建 |

---

## 二、系统架构

```
┌──────────────────────────── 浏览器前端（React 18 + Ant Design）───────────────────────────┐
│   产品商城首页 · AI 顾问对话页 · 投保页 · SSE 流式消息 / 条款来源引用 / 方案确认卡片          │
└───────────────────────────────────────────────┬─────────────────────────────────────────────┘
                                                 │ HTTP / SSE（/api/v1）
┌───────────────────────────────────────────────▼─────────────────────────────────────────────┐
│                              FastAPI 后端（agent-service）                                    │
│  分层：Router → Service → Repository → ORM Model                                               │
│  ┌──────────────────── LangGraph 多 Agent 编排主图 ────────────────────────────┐              │
│  │  意图路由节点 ──► 闲聊子图 / 保险顾问子图 / 理赔(预留) / 转人工(预留) / 兜底  │              │
│  │                  工具：候选产品检索 · 条款检索(RAG) · 方案保存(人机确认)       │              │
│  └───────────────────────────────────────────────────────────────────────────┘              │
└───────┬────────────────────────────────────────────┬──────────────────────────┬──────────────┘
        │                                            │                          │
┌───────▼────────┐                          ┌──────────▼─────────┐          ┌────▼─────────┐
│  PostgreSQL 16  │                          │  Milvus 向量库      │          │  Ollama      │
│  业务产品 / 会话 │                          │ 稠密 + 稀疏混合检索  │          │ 嵌入模型      │
│  方案 / 方案项   │                          │ gte-rerank-v2 重排 │          │ qwen3-embedding│
│  Checkpointer 快照│                         └────────────────────┘          └──────────────┘
└─────────────────┘
```

### 后端模块划分

```
agent-service/app/
├── agents/                # LangGraph Agent 层
│   ├── orchestrator.py    # 主工作流：意图路由 + 子图组装
│   ├── intent_router.py   # 意图识别（规则寒暄 + LLM 结构化输出）
│   ├── chitchat.py        # 闲聊子图（限制连续闲聊轮次）
│   ├── insurance_advisor.py# 保险顾问子 Agent（绑定工具）
│   ├── tools.py           # Agent 可调用的业务工具
│   └── schemas.py         # 图状态、上下文、意图结果定义
├── rag/                   # RAG 流水线
│   ├── pipeline.py        # PDF 解析 → Markdown 优化 → 父子分块 → 入库
│   ├── retriever.py       # 混合检索 + 重排 + 父子文档召回组装
│   └── repository.py      # 父块持久化
├── modules/               # 业务模块（统一 Router/Service/Repository/Schema/Model）
│   ├── product/           # 保险产品
│   ├── chat_thread/      # 会话管理与历史消息
│   ├── chat/              # AI 对话（SSE 流式）
│   └── insurance_plan/    # 保险方案与方案项
├── infra/                 # 数据库引擎、Checkpointer 连接池
├── core/                  # 配置、日志、异常
└── scripts/ingest_rag.py  # 知识库批量构建脚本
```

---

## 三、核心功能与实现要点

### 1. 多 Agent 对话编排（LangGraph）

- **主图（StateGraph）**：入口为意图路由节点，依据识别结果分流到闲聊子图、保险顾问子图，以及理赔、转人工、兜底等分支；
- **意图识别**：先由正则规则匹配问候、感谢、告别等寒暄并直接固定回复；其余消息交给 LLM，通过 `with_structured_output` 输出结构化意图结果；模型异常时降级到兜底分支；
- **子图复用父图检查点**：闲聊、保险顾问子图编译时复用主图 Checkpointer，子图私有状态可随会话一起持久化；
- **闲聊限流**：连续闲聊超过 3 轮后主动引导用户回到保险业务。

### 2. RAG 保险条款问答

- **知识库构建**：MinerU 解析条款 PDF → LLM 校正错乱的 Markdown 标题层级 → 按 Markdown 标题切分父块、按字符长度切分子块；子块写入 Milvus，父块写入 PostgreSQL，二者通过 `parent_id` 关联；
- **混合检索**：稠密向量（Ollama qwen3-embedding:0.6b，1024 维）+ BM25 稀疏向量（中文分词）双路召回，再经 gte-rerank-v2 重排；
- **父子文档召回**：先用子块检索定位相关段落，提取 `parent_id` 去重后批量取回完整父块，兼顾召回粒度与回答上下文完整性；
- **来源可追溯**：检索到的条款以 `[ref-001]` 形式编号，随自定义事件推送到前端展示；系统提示词约束 Agent 必须基于检索结果回答，无相关条款时如实告知。

### 3. 工具调用与人机确认

保险顾问 Agent 绑定三个工具：

| 工具 | 作用 |
| --- | --- |
| `query_candidate_products` | 按险种、保费预算查询候选产品列表 |
| `query_product_clause` | 在指定产品内检索条款原文，并回传来源引用 |
| `save_insurance_plan` | 用户确认后保存推荐方案；保存前通过 LangGraph `interrupt` 暂停，等待前端「同意 / 拒绝」回执后再继续 |

### 4. 会话状态持久化与中断恢复

- 使用 `AsyncPostgresSaver` 作为 LangGraph Checkpointer，把消息历史、当前工作流、引用来源等状态快照存入 PostgreSQL；
- 保存方案触发中断时，后端暂停执行并把确认信息推送给前端；用户在确认卡片操作后，请求携带 `decision` 通过 `Command(resume=...)` 恢复工作流；
- 删除会话时同步清理 Checkpointer 状态与会话元数据；历史消息从 Agent 状态快照中还原，并按消息 ID 匹配对应条款引用。

### 5. SSE 流式对话

- 对话接口基于 `astream_events` v3 协议消费异步事件流，向前端推送四类事件：
  - `message`：AI 回复文本增量；
  - `additional_info`：本轮回答对应的条款来源；
  - `interrupt`：方案等待用户确认；
  - `done`：本轮响应结束标识；
- 前端原生 `fetch` 读取响应流，按 SSE 协议解析事件与数据。

### 6. 工程化设计

- **分层架构**：业务模块统一遵循 Router → Service → Repository → ORM Model，请求级会话由依赖注入提供；
- **配置管理**：pydantic-settings 分层读取 `.env`（应用、数据库、模型、RAG、日志），类型安全；
- **异常处理**：自定义业务异常基类，全局异常处理器统一返回 `{code, message}` 结构；
- **资源管理**：lifespan 启动时检查数据库连接、初始化 Checkpointer 与 Agent，关闭时释放 RAG、Checkpointer 与数据库连接池；
- **连接池**：SQLAlchemy 异步引擎配置连接数、回收周期、`pool_pre_ping` 存活探测。

---

## 四、目录结构

```
hm-insurance/
├── agent-service/            # 后端 FastAPI 服务
│   ├── app/                 # 业务代码（见上方模块划分）
│   ├── data/raw/            # 保险条款、费率表 PDF 原始资料
│   ├── scripts/ingest_rag.py # RAG 知识库构建脚本
│   ├── pyproject.toml       # Python 依赖与 uv 配置
│   └── .env                 # 本地环境变量（已被 .gitignore 忽略，勿提交）
├── frontend/                # React + TypeScript 前端
│   ├── src/
│   ├── Dockerfile           # 多阶段构建：Node 编译 → Nginx 托管
│   ├── nginx.conf
│   └── .env.example
└── deploy/
    ├── docker-compose.yml   # PostgreSQL / etcd / MinIO / Milvus / Attu
    ├── milvus/user.yaml
    └── postgres/init/       # 业务表结构初始化 SQL 与演示数据
```

---

## 五、快速启动

### 1. 前置依赖

- Python 3.14、[uv](https://docs.astral.sh/uv/)（或 pip）
- Node.js 20、npm
- Docker（用于启动 PostgreSQL、Milvus 及其依赖组件）
- 本地 Ollama 并拉取嵌入模型：

```bash
ollama pull qwen3-embedding:0.6b
```

### 2. 启动基础组件

在 `deploy/` 目录下执行：

```bash
cd deploy
docker compose up -d postgres etcd minio milvus attu
```

| 组件 | 默认端口 | 说明 |
| --- | --- | --- |
| PostgreSQL | 5432 | 业务数据与 Checkpointer 快照 |
| Milvus | 19530 | 向量检索库 |
| Attu | 3000 | Milvus 可视化管理界面 |

PostgreSQL 启动时自动执行 `deploy/postgres/init/` 下的初始化 SQL，创建业务表并写入 12 款演示保险产品（医疗、重疾、寿险、意外）。

### 3. 配置后端环境变量

在 `agent-service/` 目录复制环境变量并按需填写：

```bash
cd agent-service
# 依据下方清单创建 .env（.env 已被 .gitignore 忽略，不会进入 Git 仓库）
```

| 变量 | 说明 |
| --- | --- |
| `APP_NAME` / `APP_HOST` / `APP_PORT` / `APP_DEBUG` | 应用名称、监听地址、端口、调试开关 |
| `DB_HOST` / `DB_PORT` / `DB_NAME` / `DB_USER` / `DB_PASSWORD` | PostgreSQL 连接信息 |
| `DEEPSEEK_API_KEY` / `CHAT_MODEL` / `DEEPSEEK_BASE_URL` | DeepSeek 大模型 API |
| `MINERU_TOKEN` | MinerU PDF 解析服务 Token |
| `MILVUS_HOST` / `MILVUS_PORT` | Milvus 连接信息 |
| `LOGGING_LEVEL` | 日志级别 |

> **安全提醒**：API Key、Token 等敏感信息只写在本地 `.env` 中；提交到 GitHub 前请确认仓库内不包含任何真实密钥。

### 4. 构建 RAG 知识库（首次启动前执行）

```bash
cd agent-service
uv sync
uv run python scripts/ingest_rag.py
```

脚本会遍历数据库中的产品，解析对应条款 PDF、切分并写入 Milvus 与 PostgreSQL。

### 5. 启动后端服务

```bash
cd agent-service
uv run uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
```

健康检查：`GET http://127.0.0.1:8001/health`

### 6. 启动前端

```bash
cd frontend
npm install
npm run dev
```

前端默认运行在 `http://127.0.0.1:5173`，开发环境通过 Vite 代理将 `/api` 转发到后端 `8001`；后端地址可在 `frontend/.env.local` 中通过 `VITE_BACKEND_HOST`、`VITE_BACKEND_PORT` 调整。

---

## 六、主要接口一览

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/health` | 服务健康检查 |
| GET | `/api/v1/products` | 产品列表（可按险种 `category` 过滤） |
| GET | `/api/v1/products/candidates` | 候选产品查询（Agent 工具使用） |
| POST | `/api/v1/chat` | AI 对话，SSE 流式返回 |
| POST | `/api/v1/chat-threads` | 创建会话 |
| GET | `/api/v1/chat-threads` | 当前用户会话列表 |
| PATCH | `/api/v1/chat-threads/{thread_id}` | 重命名会话 |
| DELETE | `/api/v1/chat-threads/{thread_id}` | 删除会话（含 Checkpointer 状态） |
| GET | `/api/v1/chat-threads/{thread_id}/messages` | 会话历史消息（含条款引用） |
| GET | `/api/v1/insurance-plans/{plan_id}` | 保险方案详情 |
| PATCH | `/api/v1/insurance-plans/{plan_id}/items/{item_id}/insured` | 方案项标记为已投保 |

---

## 七、当前范围与后续规划

**已实现**：产品浏览、多轮 AI 对话、意图分流、RAG 条款问答与来源引用、产品候选推荐、方案保存（人机确认）、会话管理与历史回看、方案详情查看。

**预留 / 演示状态**：

- 理赔咨询、转人工为工作流预留节点，尚未接入完整业务；
- 部分保费试算、报价链路为教学 Mock 实现，表结构中已预留保险公司 API 适配器与动态表单 Schema 扩展位；
- 登录鉴权为演示简化实现（前端本地会话 + `x-user-id` 请求头），生产环境需替换为正式认证授权方案。

**可延伸方向**：接入真实保险公司报价 / 投保接口、完善理赔流程、补充单元测试与接口测试、容器化一键编排部署。
