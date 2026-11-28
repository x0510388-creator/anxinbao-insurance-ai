# 安心保（hm-insurance）项目说明文档

> 这是一份写给**零基础学习者**的项目导览：这个项目能做什么、用了哪些技术、每项技术具体负责什么、代码分别在什么地方。
>
> 阅读建议：先看第 1～3 节建立整体印象，再按兴趣阅读第 4 节的技术详解和第 6 节的业务流程。

---

## 目录

1. [项目简介](#1-项目简介)
2. [功能一览](#2-功能一览)
3. [整体架构](#3-整体架构)
4. [技术栈详解](#4-技术栈详解)
5. [目录结构](#5-目录结构)
6. [核心业务流程](#6-核心业务流程)
7. [数据库表说明](#7-数据库表说明)
8. [本地运行步骤](#8-本地运行步骤)
9. [配置项说明](#9-配置项说明)
10. [项目现状与限制](#10-项目现状与限制)
11. [新手学习路线与术语表](#11-新手学习路线与术语表)

---

## 1. 项目简介

**安心保** 是一个「保险商城 + AI 智能保险顾问」的教学演示项目。

它由两部分组成：

- **保险商城前端**：浏览保险产品、按险种筛选、查看产品详情；
- **AI 智能顾问后端**：通过聊天理解用户需求，推荐保险组合，基于保险条款回答条款问题，并在用户确认后保存方案；用户还可以从方案卡片进入投保流程，把某个产品标记为「已投保」。

项目里同时出现了三类典型工程能力，非常适合作为综合练习：

1. **常规 Web 全栈**：React 前端 + FastAPI 后端 + PostgreSQL 数据库；
2. **AI Agent**：LangGraph 工作流编排、意图识别、工具调用、人工确认（Human-in-the-loop）；
3. **RAG（检索增强生成）**：把保险条款 PDF 变成可检索的知识库，让大模型「有据可查」地回答问题。

> ⚠️ 注意：这是一个**演示项目**。登录是前端模拟的，理赔和转人工只做了占位，不涉及真实保险销售、真实支付或真实保单。

---

## 2. 功能一览

| 功能 | 用户看到的样子 | 主要实现位置 |
| --- | --- | --- |
| 保险商城 | 首页展示产品卡片，可按医疗险/重疾险/寿险/意外险筛选 | `frontend/src/HomePage.tsx`、`agent-service/app/modules/product/` |
| 产品详情 | 点击产品弹出简介、承保公司、适合人群、保费、亮点 | `frontend/src/HomePage.tsx`、`ProductCard.tsx` |
| 模拟登录 | 点击登录直接进入演示账号，信息保存在浏览器 localStorage | `frontend/src/AuthModal.tsx`、`auth.ts` |
| 会话管理 | 新建、切换、重命名、删除聊天会话 | `frontend/src/AdvisorPage.tsx`、`agent-service/app/modules/chat_thread/` |
| 流式聊天 | AI 回复像打字一样逐段出现，不用等整段生成完 | `agent-service/app/modules/chat/`、`frontend/src/api.ts` |
| 意图识别 | 自动判断用户是要闲聊、咨询推荐、理赔还是转人工 | `agent-service/app/agents/intent_router.py`、`orchestrator.py` |
| 条款问答（RAG） | 回答保险条款问题时给出 `[ref-xxx]` 角标，点开可看原文 | `agent-service/app/rag/`、`frontend/src/AdvisorPage.tsx` |
| 智能推荐 | 收集年龄、职业、预算等信息，查询候选产品并推荐组合 | `agent-service/app/agents/tools.py`、`insurance_advisor.py` |
| 方案确认 | AI 生成方案后弹出确认卡片，用户可「确认保存」或「继续调整」 | `save_insurance_plan` 工具 + LangGraph `interrupt` |
| 投保状态 | 方案产品卡片显示未投保/投保中/已投保，可进入投保页 | `insurance_plan` 模块、`ApplicationPage.tsx` |
| 理赔 / 转人工 | 目前返回固定提示，属于后续扩展点 | `agent-service/app/agents/orchestrator.py` |

---

## 3. 整体架构

```text
┌─────────────────────────────────────────────────────────────┐
│                        浏览器（用户）                        │
│  React 18 + TypeScript + Ant Design + Vite（开发端口 5173）  │
│  页面：商城首页 / 智能顾问 / 投保流程                         │
└───────────────────────────┬─────────────────────────────────┘
                            │  HTTP / SSE（/api/v1/...）
                            │  开发时 Vite 代理，部署时 Nginx 代理
┌───────────────────────────▼─────────────────────────────────┐
│                 FastAPI 后端（端口 8001）                    │
│  ┌───────────────────────────────────────────────────────┐  │
│  │ 业务模块 modules/                                     │  │
│  │  product（产品） chat_thread（会话） chat（对话流）   │  │
│  │  insurance_plan（保险方案/投保状态）                  │  │
│  └───────────────────────────────────────────────────────┘  │
│  ┌───────────────────────────────────────────────────────┐  │
│  │ AI Agent（LangGraph）                                 │  │
│  │  主图：意图路由 → 闲聊子图 / 保险顾问子图 / 理赔 / …  │  │
│  │  保险顾问子图工具：查产品、查条款、保存方案           │  │
│  └───────────────────────────────────────────────────────┘  │
│  ┌───────────────────────────────────────────────────────┐  │
│  │ RAG：PDF 解析 → 切分 → 向量化 → 混合检索 → 重排       │  │
│  └───────────────────────────────────────────────────────┘  │
└───────┬───────────────────┬───────────────────┬─────────────┘
        │                   │                   │
        ▼                   ▼                   ▼
┌───────────────┐   ┌───────────────┐   ┌─────────────────────┐
│ PostgreSQL 16 │   │    Milvus 3   │   │  外部 AI 服务        │
│ 业务表         │   │ 子块向量库     │   │  DeepSeek（大模型）  │
│ 会话状态       │   │ 稠密 + 稀疏    │   │  MinerU（PDF 解析）  │
│ 父知识块       │   │               │   │  DashScope（重排）   │
└───────────────┘   └───────────────┘   │  Ollama（向量化）    │
                                        └─────────────────────┘
```

一句话理解整条链路：

> **浏览器发消息 → FastAPI 收到 → LangGraph 判断意图 → 保险顾问 Agent 调用工具 → 工具查 PostgreSQL / 检索 Milvus → 大模型组织答案 → SSE 流式推回浏览器。**

---

## 4. 技术栈详解

下面按「前端 → 后端 → 数据库 → AI → RAG → 工程化」的顺序介绍。每项技术都会说明：**它是什么、在本项目里干什么、代码在哪**。

### 4.1 前端

#### React 18

- **是什么**：由 Meta（Facebook）开源的 JavaScript UI 库，用「组件」的方式搭建页面。
- **打个比方**：页面像乐高，`ProductCard`、`AuthModal` 是一块块积木，React 负责把它们拼起来，并在数据变化时自动更新界面。
- **本项目中的作用**：所有页面和交互都由 React 组件实现，例如 `HomePage`（商城首页）、`AdvisorPage`（聊天顾问）、`ApplicationPage`（投保流程）。
- **代码位置**：`frontend/src/*.tsx`

#### TypeScript

- **是什么**：JavaScript 的「带类型版本」。给变量、函数参数、接口返回值标注类型，写错时编辑器会提前报错。
- **本项目中的作用**：定义 `Product`、`ChatThread`、`PlanInterrupt` 等数据结构，减少前后端字段对不上导致的 bug。
- **代码位置**：`frontend/src/types.ts`，以及所有 `.ts` / `.tsx` 文件。

#### Vite

- **是什么**：新一代前端构建工具，负责启动开发服务器、热更新、打包生产文件。
- **本项目中的作用**：
  - `npm run dev` 启动本地开发服务器（5173 端口）；
  - 把 `/api` 请求代理到后端 `127.0.0.1:8001`，避免跨域问题；
  - `npm run build` 生成可部署的 `dist/` 静态文件。
- **代码位置**：`frontend/vite.config.ts`、`package.json`

#### Ant Design 5（antd）

- **是什么**：蚂蚁集团开源的企业级 React 组件库，提供按钮、表单、弹窗、抽屉、步骤条等现成组件。
- **本项目中的作用**：登录弹窗、产品详情弹窗、会话侧边栏、方案确认卡片、投保步骤条等 UI 都由 antd 组件组成。
- **代码位置**：`frontend/src/*.tsx`，样式在 `styles.css`。

#### 原生 Fetch + ReadableStream（SSE 客户端）

- **是什么**：浏览器自带的网络请求 API，以及用于读取「流式响应」的 `ReadableStream`。
- **本项目中的作用**：普通接口用 `fetch`；聊天接口返回的是 SSE（服务器推送事件），前端用 `reader.read()` 一段段读取并解析成聊天内容。
- **代码位置**：`frontend/src/api.ts` 中的 `streamChat`、`handleSseEvent`。

#### localStorage（演示登录）

- **是什么**：浏览器提供的本地键值存储，刷新页面后数据还在。
- **本项目中的作用**：保存「登录用户」信息。当前登录是演示逻辑，直接使用固定用户（`heima`，用户 ID 为 1），真正的生产项目应替换为 JWT / 单点登录。
- **代码位置**：`frontend/src/auth.ts`、`AuthModal.tsx`

---

### 4.2 后端

#### Python 3.14

- **是什么**：项目后端使用的编程语言。
- **本项目中的作用**：编写 FastAPI 服务、AI Agent、RAG 流程和数据库访问代码。
- **代码位置**：`agent-service/`

#### FastAPI

- **是什么**：高性能 Python Web 框架，用类型注解声明接口，自带数据校验和自动生成的 API 文档。
- **本项目中的作用**：
  - 提供 `/api/v1/products`、`/api/v1/chat` 等接口；
  - 通过「依赖注入」（`Depends`）为每个请求创建数据库会话、组装 Service；
  - 启动时初始化数据库连接、LangGraph Checkpointer 和 Agent；
  - 访问 `http://127.0.0.1:8001/docs` 可以看到自动生成的接口文档。
- **代码位置**：`agent-service/app/main.py` 以及各模块的 `router.py`。

#### Uvicorn

- **是什么**：ASGI 服务器，负责真正监听端口、接收 HTTP 请求并交给 FastAPI 处理。
- **本项目中的作用**：运行后端服务（默认端口 8001）。
- **代码位置**：`agent-service/app/main.py` 末尾的 `uvicorn.run(...)`。

#### Pydantic 2 + pydantic-settings

- **是什么**：
  - Pydantic：用 Python 类定义数据结构，自动做类型校验和序列化；
  - pydantic-settings：从环境变量或 `.env` 文件读取配置。
- **本项目中的作用**：
  - 定义接口的请求/响应结构（如 `ChatRequest`、`InsurancePlanDetail`）；
  - 定义 Agent 的结构化输出（`RouteResult`）；
  - 把 `.env` 中的数据库、模型、Milvus 配置加载为 `settings` 对象。
- **代码位置**：`agent-service/app/core/config.py`、各模块 `schemas.py`、`agents/schemas.py`。

#### SSE（Server-Sent Events）

- **是什么**：一种「服务器持续向前端推送文本」的 HTTP 技术，适合大模型逐字输出。
- **本项目中的作用**：`POST /api/v1/chat` 返回事件流，事件类型包括：
  - `message`：AI 回复的文本片段；
  - `additional_info`：产品、条款引用等附加信息；
  - `interrupt`：需要用户确认方案的通知；
  - `done`：本次流结束；
  - `error`：错误提示。
- **代码位置**：`agent-service/app/modules/chat/service.py`、`frontend/src/api.ts`。

#### 分层结构（Router → Service → Repository → Model）

- **是什么**：一种常见的后端代码组织方式，每层只做一件事。
- **本项目中的作用**：
  - `router.py`：解析 HTTP 请求、返回响应；
  - `service.py`：写业务规则（例如「只能看自己的方案」）；
  - `repository.py`：拼 SQL、访问数据库；
  - `models.py`：定义数据库表对应的 Python 类。
- **好处**：职责清晰，改数据库不影响接口，改业务不影响路由。
- **代码位置**：`agent-service/app/modules/*/`。

---

### 4.3 数据库

#### PostgreSQL 16

- **是什么**：开源关系型数据库，用表、行、列存储结构化数据。
- **本项目中的作用**：保存保险产品、聊天会话、保险方案、方案项、父知识块，以及 LangGraph 的对话状态。
- **部署位置**：`deploy/docker-compose.yml` 中的 `postgres` 服务；建表和演示数据在 `deploy/postgres/init/`。

#### SQLAlchemy 2.0（异步 ORM）

- **是什么**：Python 最流行的 ORM（对象关系映射）库。ORM 让你用 Python 对象操作数据库，而不用手写大量 SQL。
- **本项目中的作用**：定义 `Product`、`ChatThread`、`InsurancePlan` 等模型，用 `select()` 查询数据，用 `async with session.begin()` 管理事务。
- **代码位置**：`agent-service/app/common/models.py`、各模块 `models.py` / `repository.py`。

#### asyncpg + 连接池

- **是什么**：PostgreSQL 的异步驱动；连接池用于复用数据库连接，避免每次请求都重新建立连接。
- **本项目中的作用**：FastAPI 是异步框架，使用异步驱动可以让等待数据库时去处理其他请求；连接池参数在 `.env` 中配置（`DB_POOL_SIZE` 等）。
- **代码位置**：`agent-service/app/infra/database.py`

#### LangGraph Checkpointer（对话状态持久化）

- **是什么**：LangGraph 提供的「存档」机制，把每一步工作流状态保存到数据库。
- **本项目中的作用**：
  - 每个聊天会话对应一个 `thread_id`；
  - 消息历史、当前工作流、引用信息都自动存进 PostgreSQL；
  - 刷新页面或重新进入会话时，可以恢复完整历史；
  - 删除会话时同时删除对应的存档。
- **代码位置**：`agent-service/app/infra/checkpointer.py`、`chat_thread/service.py`。

---

### 4.4 AI / Agent

#### 大语言模型（LLM）与 DeepSeek

- **是什么**：LLM 是能理解和生成自然语言的模型。DeepSeek 是国内的大模型服务，提供兼容 OpenAI 风格的 API。
- **本项目中的作用**：
  - 判断用户意图；
  - 生成闲聊回复；
  - 理解保险需求、调用工具、组织推荐理由；
  - 清洗 MinerU 解析出来的 Markdown。
- **代码位置**：`agent-service/app/core/config.py`（模型与密钥配置）、各 Agent 文件中的 `init_chat_model`。

#### LangChain

- **是什么**：构建大模型应用的开发框架，统一不同模型厂商的调用方式，并提供工具（Tool）、结构化输出、Agent 等能力。
- **本项目中的作用**：
  - `init_chat_model(...)` 统一创建聊天模型；
  - `with_structured_output(RouteResult)` 让模型按固定结构输出意图；
  - `@tool` 把普通 Python 函数变成模型可调用的工具；
  - `create_agent(...)` 创建能「思考 → 调工具 → 再回答」的保险顾问 Agent。
- **代码位置**：`agent-service/app/agents/`

#### LangGraph

- **是什么**：LangChain 团队推出的「用图编排 Agent 工作流」的框架。图由节点（Node）和边（Edge）组成，状态（State）在节点之间传递。
- **本项目中的作用**：
  - 主图 `orchestrator.py`：先进入 `route` 节点识别意图，再跳转到不同子图/节点；
  - 子图 `chitchat.py`：处理与保险无关的闲聊，并限制连续闲聊次数；
  - 子图 `insurance_advisor.py`：保险顾问 Agent，可调用三个工具；
  - `interrupt`：在保存方案前暂停工作流，等用户点击「确认/拒绝」，再把用户决定传回继续执行；
  - `astream_events`：把执行过程转换成 SSE 事件推给前端。
- **代码位置**：`agent-service/app/agents/orchestrator.py`、`chitchat.py`、`insurance_advisor.py`。

#### Agent 工具（Tools）

Agent 本身只会「说话」，真正查数据要靠工具。本项目有三个工具：

| 工具 | 作用 | 代码位置 |
| --- | --- | --- |
| `query_candidate_products` | 按险种、预算查询候选产品 | `agents/tools.py` |
| `query_product_clause` | 用 RAG 检索指定产品的条款 | `agents/tools.py` |
| `save_insurance_plan` | 用户确认后把方案写入数据库 | `agents/tools.py` |

#### 意图识别（规则 + 模型）

- **是什么**：先判断用户这句话属于哪类业务，再交给对应流程。
- **本项目中的作用**：
  - 简单的「你好 / 谢谢 / 再见」用正则规则直接回复，速度快、成本低；
  - 其余消息交给大模型，输出 `recommendation_plan`、`claim`、`human_handoff`、`chitchat`、`fallback` 之一。
- **代码位置**：`agent-service/app/agents/intent_router.py`。

---

### 4.5 RAG（检索增强生成）

**RAG 是什么？**

大模型的训练数据里没有你公司的保险条款。直接问它，它可能一本正经地编造（叫「幻觉」）。RAG 的思路是：**先去资料库查资料，再把查到的资料交给模型，让模型根据资料回答**。

打个比方：闭卷考试容易瞎写，开卷考试可以翻书。RAG 就是给模型配了一本可检索的「书」。

本项目的 RAG 流程如下：

```text
保险条款 PDF
   │  ① MinerU 解析
   ▼
Markdown 文本
   │  ② 大模型整理标题层级、修正表格错乱
   ▼
规整的 Markdown
   │  ③ 按标题切「父块」，再按长度切「子块」
   ├──────────────► PostgreSQL.parent_chunks（保存父块全文）
   ▼
子块（500 字左右，带章节路径）
   │  ④ Ollama 向量化；同时建立 BM25 稀疏索引
   ▼
Milvus（稠密向量 + 稀疏向量）
   │  ⑤ 用户提问时：向量检索 + 关键词检索 → 重排
   ▼
命中的子块 → 找到 parent_id → 回 PostgreSQL 取父块全文
   │  ⑥ 带 ref-001 编号返回给 Agent：既写入引用事件，又交给模型组织答案
   ▼
前端展示 [1][2] 角标，点击查看条款原文
```

#### MinerU

- **是什么**：文档解析工具，专门把 PDF（尤其是带表格、复杂排版的 PDF）转成 Markdown。
- **本项目中的作用**：把 `data/raw/kb/` 下的保险条款 PDF 转成文本。
- **代码位置**：`agent-service/app/rag/pipeline.py` 中的 `_parse_and_optimize`。
- **注意**：需要配置 `MINERU_TOKEN`，并安装/联网使用对应服务。

#### 文本切分（Parent-Child Chunking）

- **是什么**：把长文档切成小块，方便检索。本项目用了「父子块」策略：
  - **父块**：按 Markdown 标题切，保留完整章节，存 PostgreSQL；
  - **子块**：在父块内再按 500 字切分，存 Milvus，并记录所属父块 ID。
- **为什么这样做**：检索时用小块（更精准），返回答案时用大块（上下文更完整）。
- **代码位置**：`agent-service/app/rag/pipeline.py` 中的 `_chunk`。

#### Ollama + qwen3-embedding:0.6b

- **是什么**：
  - Ollama：在本机运行开源模型的工具；
  - Embedding（嵌入）模型：把一段文字转换成一串数字（向量），语义相近的文字向量也相近。
- **本项目中的作用**：把子块和用户问题转成 1024 维向量，供 Milvus 做相似度检索。
- **注意**：需要本机安装 Ollama 并提前拉取模型：
  ```bash
  ollama pull qwen3-embedding:0.6b
  ```
- **代码位置**：`agent-service/app/rag/__init__.py`、`scripts/ingest_rag.py`。

#### Milvus 3 + 混合检索 + 重排

- **是什么**：
  - Milvus：开源向量数据库，专门存储和检索向量；
  - 混合检索：同时使用「稠密向量检索（语义）」和「稀疏 BM25 检索（关键词）」；
  - 重排（Rerank）：对初步召回的结果再精排一次，提高相关性。
- **本项目中的作用**：
  - `insurance_collection` 集合同时存 `dense` 和 `sparse` 两个向量字段；
  - 查询时用 `product_id` 过滤，只检索指定产品的条款；
  - 使用阿里 DashScope 的 `gte-rerank-v2` 模型做重排；
  - 中文分词通过 `BM25BuiltInFunction(analyzer_params={"type": "chinese"})` 配置。
- **代码位置**：`agent-service/app/rag/__init__.py`（初始化）、`retriever.py`（检索与重排）。

#### 引用编号（ref-001）

- **是什么**：给每个检索到的条款片段编号，要求模型在回答里引用编号。
- **本项目中的作用**：
  - 工具返回 `{"ref-001": {"content": ..., "clause_name": ...}}`；
  - 同时通过 LangGraph 的自定义流事件 `additional_info` 推给前端；
  - 前端把正文中的 `[ref-001]` 变成可点击角标，右侧抽屉展示条款原文。
- **代码位置**：`agents/tools.py` 中的 `query_product_clause`、`chat/service.py`、`frontend/src/AdvisorPage.tsx`。

---

### 4.6 工程化与运行环境

#### uv

- **是什么**：Rust 编写的 Python 包管理工具，速度快，能根据 `pyproject.toml` / `uv.lock` 安装依赖。
- **本项目中的作用**：安装后端依赖、运行脚本。
- **常用命令**：
  ```bash
  cd agent-service
  uv sync                 # 安装依赖
  uv run python -m app.main
  ```

#### Docker 与 Docker Compose

- **是什么**：
  - Docker：把应用及运行环境打包成「容器」，保证到哪都能跑；
  - Docker Compose：用 YAML 文件一次启动多个容器。
- **本项目中的作用**：一键启动 PostgreSQL、Milvus 及其依赖（etcd、MinIO）和可视化管理工具 Attu。
- **代码位置**：`deploy/docker-compose.yml`

| 容器 | 作用 | 端口 |
| --- | --- | --- |
| `postgres` | 关系型数据库 | 5432 |
| `etcd` | Milvus 的元数据存储 | 内部使用 |
| `minio` | Milvus 的对象存储 | 9000 / 9001 |
| `milvus` | 向量数据库 | 19530 |
| `attu` | Milvus 网页管理界面 | 3000 |

#### Nginx

- **是什么**：高性能 Web 服务器 / 反向代理。
- **本项目中的作用**：前端生产镜像中，Nginx 负责：
  - 提供打包后的静态文件；
  - 把 `/api` 请求转发给后端；
  - 关闭代理缓冲，保证 SSE 流式输出不被缓存。
- **代码位置**：`frontend/nginx.conf`、`frontend/Dockerfile`

#### structlog

- **是什么**：结构化日志库，输出带级别、时间、上下文信息的日志。
- **本项目中的作用**：打印启动、意图识别、RAG 初始化、数据库连接等日志，便于排查问题。
- **代码位置**：`agent-service/app/core/logging.py`

#### `.env` 与 `.gitignore`

- **是什么**：`.env` 保存密钥和本地配置；`.gitignore` 告诉 Git 哪些文件不要提交。
- **本项目中的作用**：DeepSeek Key、MinerU Token、数据库密码等放在 `.env` 中，避免泄露；`node_modules`、`__pycache__`、`dist` 等不进入版本库。

---

## 5. 目录结构

```text
hm-insurance/
├── README.md                     # 本文档
├── deploy/
│   ├── docker-compose.yml        # PostgreSQL / Milvus / etcd / MinIO / Attu
│   ├── milvus/user.yaml          # Milvus 配置
│   └── postgres/init/
│       ├── 01-init-biz-schema.sql    # 业务表 + 演示数据
│       └── 02-init-agent-schema.sql  # 会话表 + 父知识块表
│
├── agent-service/                # Python 后端
│   ├── pyproject.toml            # 依赖声明
│   ├── uv.lock                   # 依赖锁定
│   ├── .env                      # 本地配置（不提交到 Git）
│   ├── data/raw/
│   │   ├── kb/                   # 保险条款 PDF（RAG 数据源）
│   │   └── rate_tables/          # 费率表 PDF（演示数据）
│   ├── scripts/
│   │   └── ingest_rag.py         # 构建 RAG 知识库的脚本
│   └── app/
│       ├── main.py               # FastAPI 入口、生命周期、路由注册
│       ├── core/                 # 配置、异常、日志
│       ├── common/models.py      # SQLAlchemy 基类与时间戳混入
│       ├── infra/                # 数据库引擎、连接池、LangGraph Checkpointer
│       ├── modules/
│       │   ├── product/          # 产品查询
│       │   ├── chat_thread/      # 会话增删改查、历史消息
│       │   ├── chat/             # SSE 流式对话
│       │   └── insurance_plan/   # 保险方案与投保状态
│       ├── agents/
│       │   ├── orchestrator.py   # LangGraph 主图
│       │   ├── intent_router.py  # 意图识别
│       │   ├── chitchat.py       # 闲聊子图
│       │   ├── insurance_advisor.py  # 保险顾问子图
│       │   ├── tools.py          # Agent 可调用的工具
│       │   └── schemas.py        # Agent 状态与结构化输出
│       └── rag/
│           ├── __init__.py       # Milvus、Embedding、Pipeline 初始化
│           ├── pipeline.py       # PDF → Markdown → 切块 → 入库
│           ├── retriever.py      # 混合检索 + 重排 + 父块回查
│           ├── repository.py     # 父块数据库访问
│           └── models.py         # 父块 ORM 模型
│
└── frontend/                     # React 前端
    ├── package.json
    ├── vite.config.ts            # 开发代理配置
    ├── Dockerfile / nginx.conf   # 生产镜像
    └── src/
        ├── App.tsx               # 极简路由（/、/advisor、/apply）
        ├── HomePage.tsx          # 商城首页
        ├── AdvisorPage.tsx       # 智能顾问聊天页
        ├── ApplicationPage.tsx   # 投保流程页
        ├── AuthModal.tsx         # 模拟登录
        ├── api.ts                # 所有后端请求 + SSE 解析
        ├── auth.ts               # localStorage 会话
        ├── additionalInfo.ts     # 附加信息（条款/产品/保单）归一化
        ├── MarkdownMessage.tsx   # 轻量 Markdown 渲染 + 引用角标
        ├── types.ts              # 前端类型定义
        └── styles.css            # 页面样式
```

---

## 6. 核心业务流程

### 6.1 浏览保险商城

1. 浏览器打开 `/`，`HomePage` 调用 `GET /api/v1/products`；
2. 后端 `ProductRepository` 查询 `products` 表中 `status = 'active'` 的数据；
3. 前端按险种筛选（`category=medical` 等），展示产品卡片；
4. 点击卡片弹出详情，点击「咨询顾问」进入 `/advisor`（未登录会先弹登录框）。

### 6.2 一次聊天请求的完整链路

```text
① 前端 streamChat() POST /api/v1/chat
      body: { thread_id, message }
      header: x-user-id
② ChatService 校验会话是否属于当前用户
③ 读取 LangGraph 快照，若有未处理的方案确认，提示先处理
④ 把消息交给主图 astream_events()
⑤ route 节点识别意图
      ├─ chitchat → 闲聊子图 → 生成回复
      └─ recommendation_plan → 保险顾问子图
             ├─ 查询候选产品（工具）
             ├─ 查询条款（工具 → RAG）
             └─ 保存方案（工具 → interrupt 暂停）
⑥ 每一步产生的文本 / 附加信息 / 中断，被转换为 SSE 事件
⑦ 前端逐段渲染；遇到 interrupt 显示确认卡片
⑧ 用户点击确认后，前端再次 POST /api/v1/chat，body 改为 { decision }
      LangGraph 用 Command(resume=...) 从暂停处继续执行
```

### 6.3 意图识别

- 输入：用户本轮消息 + 上一轮工作流 + 上一轮 AI 回复；
- 规则优先：完全匹配「你好」「谢谢」「再见」等寒暄，直接返回固定回复；
- 模型兜底：其余消息交给 DeepSeek，按 `RouteResult` 结构输出意图和理由；
- 异常兜底：模型调用失败时进入 `fallback`，提示用户说明需求。

对应代码：`agents/intent_router.py`、`agents/orchestrator.py`。

### 6.4 条款问答（RAG）

1. 模型判断用户问了某个产品的条款问题，调用 `query_product_clause(query, k, product_id)`；
2. Retriever 在 Milvus 中按 `product_id` 过滤，做稠密 + 稀疏混合检索；
3. 用 `gte-rerank-v2` 对候选子块重排；
4. 取子块的 `parent_id`，去 PostgreSQL 查完整父块；
5. 工具把父块内容编号为 `ref-001`、`ref-002`…，通过自定义事件推给前端，并作为工具结果返回给模型；
6. 模型根据条款内容组织回答，并在事实后标注引用编号；
7. 前端渲染角标，点击后在抽屉中查看原文，并高亮相关段落。

### 6.5 推荐方案与确认（Human-in-the-loop）

1. 模型先通过对话收集用户画像（年龄、职业、预算、关注险种等）；
2. 调用 `query_candidate_products` 查询候选产品；
3. 模型挑选组合，输出 `InsurancePlanCreate` 结构；
4. 调用 `save_insurance_plan`，工具内部执行 `interrupt(...)`，工作流暂停；
5. 前端收到 `interrupt` 事件，展示方案卡片和「确认保存 / 继续调整」按钮；
6. 用户确认 → 后端用 `Command(resume={"action": "approve"})` 继续，写入 `insurance_plans` 和 `insurance_plan_items`；
7. 用户拒绝 → 返回取消原因，模型继续调整方案。

### 6.6 投保状态更新

1. 方案卡片上的产品项显示状态（未投保 / 投保中 / 已投保）；
2. 点击「去投保」进入 `/apply?product_id=...&plan_id=...&item_id=...`；
3. 投保页是 5 步演示流程，最后点击「支付」；
4. 前端调用 `PATCH /api/v1/insurance-plans/{plan_id}/items/{item_id}/insured`；
5. 后端把该方案项状态改为 `insured`，并根据所有方案项重新推导方案整体状态：
   - 全部已投保 → `insured`
   - 部分已投保 → `applying`
   - 都未投保 → `uninsured`
6. 返回最新方案详情，前端刷新状态。

---

## 7. 数据库表说明

### 本项目 AI 服务实际使用的表

| 表名 | 作用 | 定义位置 |
| --- | --- | --- |
| `users` | 用户账户（演示用户 ID=1） | `01-init-biz-schema.sql` |
| `products` | 保险产品（12 条演示数据） | `01-init-biz-schema.sql` |
| `chat_threads` | 聊天会话元数据（标题、所属用户） | `02-init-agent-schema.sql` |
| `parent_chunks` | RAG 父知识块（条款大段原文） | `02-init-agent-schema.sql` |
| `insurance_plans` | 用户保存的保险方案 | `01-init-biz-schema.sql` |
| `insurance_plan_items` | 方案中的具体产品项及投保状态 | `01-init-biz-schema.sql` |

此外，LangGraph Checkpointer 初始化时会自动创建 `checkpoints`、`checkpoint_blobs`、`checkpoint_writes` 等表，用来保存每个会话的完整工作流状态。

### 初始化脚本中还有哪些表

`01-init-biz-schema.sql` 还包含 `rate_table_files`、`rate_plans`、`rate_table_items`、`premium_quotes`、`orders`、`policies`、`claims` 等表。它们来自早期的业务系统演示数据，当前 AI 服务**并未接入**这些表的接口；前端虽然预留了保单卡片的展示组件，但后端 Agent 目前不会生成保单数据。

---

## 8. 本地运行步骤

### 8.0 准备环境

| 工具 | 用途 | 检查命令 |
| --- | --- | --- |
| Docker Desktop | 启动 PostgreSQL / Milvus | `docker --version` |
| Python 3.14+ | 运行后端 | `python --version` |
| uv | Python 依赖管理 | `uv --version` |
| Node.js 20+ | 运行前端 | `node --version` |
| Ollama | 本地向量化模型 | `ollama --version` |
| DeepSeek API Key | 大模型调用 | 在 DeepSeek 开放平台申请 |
| MinerU Token | PDF 解析（构建知识库时需要） | 在 MinerU 平台申请 |

### 8.1 启动基础设施

在项目根目录执行：

```bash
docker compose -f deploy/docker-compose.yml up -d
```

检查容器状态：

```bash
docker ps
```

首次启动会自动执行 `deploy/postgres/init/` 下的 SQL，创建表并写入演示产品。

Milvus 管理界面：<http://localhost:3000>（Attu）。

### 8.2 配置后端环境变量

在 `agent-service/` 下创建 `.env`（该文件已被 `.gitignore` 忽略，不会提交）：

```dotenv
APP_NAME=安心保
APP_HOST=127.0.0.1
APP_PORT=8001
APP_DEBUG=true

DB_HOST=localhost
DB_PORT=5432
DB_NAME=insurance
DB_USER=insurance
DB_PASSWORD=insurance123

DEEPSEEK_API_KEY=替换成你的Key
CHAT_MODEL=deepseek-v4-flash
DEEPSEEK_BASE_URL=https://api.deepseek.com

MINERU_TOKEN=替换成你的Token

MILVUS_HOST=127.0.0.1
MILVUS_PORT=19530

LOGGING_LEVEL=INFO
```

> 如果修改了 `docker-compose.yml` 里的数据库账号密码，`.env` 也要同步修改。

### 8.3 启动后端

```bash
cd agent-service
uv sync
uv run python -m app.main
```

- 健康检查：<http://127.0.0.1:8001/health>，应返回 `{"status":"ok"}`
- 接口文档：<http://127.0.0.1:8001/docs>

> Windows 下 `app/main.py` 会特别指定 `SelectorEventLoop`，以兼容异步 PostgreSQL 驱动；推荐用上面的 `python -m app.main` 启动。

### 8.4 启动前端

另开一个终端：

```bash
cd frontend
npm install
npm run dev
```

打开 <http://localhost:5173>。Vite 会把 `/api` 请求代理到 `127.0.0.1:8001`。

点击「登录」即可进入演示账号（无需真实密码）。

### 8.5 构建 RAG 知识库（条款问答需要）

条款问答依赖 Milvus 中的向量数据，首次运行需要先导入：

```bash
# 确保 Ollama 正在运行，并已拉取嵌入模型
ollama pull qwen3-embedding:0.6b
ollama serve

cd agent-service
uv run python scripts/ingest_rag.py
```

脚本会：

1. 读取 `products` 表里的所有产品；
2. 用 MinerU 解析 `data/raw/kb/` 下对应的 PDF；
3. 调用大模型整理 Markdown；
4. 切分父块 / 子块；
5. 父块写入 PostgreSQL，子块向量写入 Milvus。

导入完成后，在顾问页询问「XX 产品的等待期是多久」即可看到带引用的回答。

### 8.6 前端生产构建（可选）

```bash
cd frontend
npm run build
```

构建产物在 `frontend/dist/`。也可以用 `frontend/Dockerfile` 构建 Nginx 镜像；Nginx 会把 `/api` 转发到 `BACKEND_HOST:BACKEND_PORT`（默认 `backend:8001`）。

---

## 9. 配置项说明

配置从 `agent-service/.env` 读取，定义在 `app/core/config.py`。

| 变量 | 是否必填 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `APP_NAME` | 是 | 无 | 应用名称 |
| `APP_HOST` | 否 | `127.0.0.1` | 监听地址 |
| `APP_PORT` | 否 | `8001` | 监听端口 |
| `APP_DEBUG` | 否 | `true` | FastAPI 调试模式 |
| `DB_HOST` | 否 | `localhost` | PostgreSQL 地址 |
| `DB_PORT` | 否 | `5432` | PostgreSQL 端口 |
| `DB_NAME` | 否 | `insurance` | 数据库名 |
| `DB_USER` | 否 | `insurance` | 数据库用户 |
| `DB_PASSWORD` | 否 | `insurance123` | 数据库密码 |
| `DB_ECHO` | 否 | `false` | 是否打印 SQL |
| `DB_POOL_SIZE` | 否 | `5` | 连接池常驻连接数 |
| `DB_MAX_OVERFLOW` | 否 | `10` | 连接池溢出连接数 |
| `DB_POOL_TIMEOUT` | 否 | `30` | 获取连接超时（秒） |
| `DB_POOL_RECYCLE` | 否 | `1800` | 连接回收时间（秒） |
| `DEEPSEEK_API_KEY` | 是 | 无 | DeepSeek 密钥 |
| `CHAT_MODEL` | 否 | `deepseek-v4-flash` | 聊天模型名称 |
| `DEEPSEEK_BASE_URL` | 否 | `https://api.deepseek.com` | 模型接口地址 |
| `MINERU_TOKEN` | 是 | 无 | MinerU 解析服务 Token |
| `MILVUS_HOST` | 否 | `127.0.0.1` | Milvus 地址 |
| `MILVUS_PORT` | 否 | `19530` | Milvus 端口 |
| `LOGGING_LEVEL` | 否 | `INFO` | 日志级别 |

前端开发代理配置（可选，写在 `frontend/.env.local`）：

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `VITE_BACKEND_HOST` | `127.0.0.1` | 后端主机 |
| `VITE_BACKEND_PORT` | `8001` | 后端端口 |

---

## 10. 项目现状与限制

已完成的模块：

- ✅ 产品列表 / 分类筛选 / 产品详情；
- ✅ 会话管理（创建、列表、重命名、删除、历史消息）；
- ✅ LangGraph 主图 + 意图路由 + 闲聊子图 + 保险顾问子图；
- ✅ SSE 流式对话与前端逐字渲染；
- ✅ RAG 知识库构建（MinerU + 父子块 + Milvus 混合检索 + 重排）；
- ✅ 条款引用展示与原文抽屉；
- ✅ 推荐方案保存前的人工确认（interrupt）；
- ✅ 保险方案详情、方案项投保状态更新、前端投保流程联动；
- ✅ 统一异常处理、结构化日志、配置管理。

当前限制与可扩展方向：

- ⚠️ **登录是演示逻辑**：前端固定使用用户 ID=1，后端直接信任 `x-user-id` 请求头。生产环境必须接入真实的 JWT / 网关鉴权（项目已预装 `pyjwt`、`pwdlib` 依赖，但尚未使用）。
- ⚠️ **理赔 / 转人工是占位**：`claim_node`、`human_handoff_node` 只返回固定文本。
- ⚠️ **投保闭环不完整**：支付后只更新方案项状态，不会创建订单或保单；`orders`、`policies`、`claims` 表尚未接入 AI 服务。
- ⚠️ **没有自动化测试和 CI**：建议先为 Service 层和 RAG 流程补充单元测试。
- ⚠️ **RAG 依赖外部服务**：MinerU 需要 Token，Embedding 依赖本机 Ollama，重排依赖 DashScope。
- 💡 可以继续做：接入真实鉴权、保费试算、订单与保单生成、理赔进度查询、会话标题自动生成、流式输出断线重连等。

---

## 11. 新手学习路线与术语表

### 推荐学习顺序

1. **HTML / CSS / JavaScript 基础** → 能看懂页面；
2. **React + TypeScript** → 从 `HomePage.tsx` 开始，理解组件、状态（`useState`）、副作用（`useEffect`）；
3. **HTTP 与 REST** → 理解 GET / POST / PATCH / DELETE，以及请求头、JSON；
4. **Python 基础 + FastAPI** → 从 `product` 模块看「路由 → 服务 → 仓储」三层；
5. **SQL 与 SQLAlchemy** → 对照 `models.py` 和数据库表理解 ORM；
6. **LangChain / LangGraph** → 先看 `intent_router.py`，再看 `orchestrator.py` 的图结构；
7. **RAG** → 按 `pipeline.py`（写入）和 `retriever.py`（查询）两条线阅读；
8. **Docker** → 理解 `deploy/docker-compose.yml` 为什么要启动这么多容器。

### 术语表

| 术语 | 通俗解释 |
| --- | --- |
| LLM | 大语言模型，能理解和生成自然语言的 AI 模型 |
| Prompt | 提示词，发给模型的指令或上下文 |
| Token | 模型处理文本的基本单位，可粗略理解为「字/词片段」 |
| Embedding | 把文字变成一串数字向量，语义越近向量越近 |
| 向量数据库 | 专门存储和检索向量的数据库，如 Milvus |
| RAG | 检索增强生成：先查资料，再让模型根据资料回答 |
| Chunk | 文档切分后的小块文本 |
| Rerank | 对初步检索结果再次排序，提高准确率 |
| Agent | 能自主决定调用哪些工具、分几步完成任务的 AI 程序 |
| Tool | Agent 可调用的函数，如查数据库、查条款 |
| Graph / State | LangGraph 中的工作流图和节点间传递的状态 |
| Checkpoint | 工作流存档，可恢复对话历史和中断点 |
| Interrupt | 工作流暂停，等待用户确认后继续 |
| SSE | 服务器推送事件，适合流式输出 |
| ORM | 对象关系映射，用代码对象操作数据库表 |
| 异步（async/await） | 等待 I/O 时先去处理其他任务，提高并发能力 |
| 容器 | 把应用和运行环境打包在一起的轻量运行单元 |

---

> 如果你只想快速体验：启动 Docker 基础设施 → 配置 `.env` → 启动后端 → 启动前端 → 打开 <http://localhost:5173> → 登录 → 「让顾问帮我选」。条款问答和产品推荐功能需要配置好 DeepSeek Key；条款问答还需要先运行一次 `scripts/ingest_rag.py`。