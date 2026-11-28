# 安心保（hm-insurance）技术详解指南

> 这是一份写给**零基础学习者**的技术导览：详细介绍项目使用的每一项技术、它们在项目中具体负责什么功能、代码在哪些位置。
>
> **阅读建议**: 按章节顺序学习，先理解整体架构，再逐个技术深入学习。

---

## 📚 目录

1. [项目整体概览](#1-项目整体概览)
2. [前端技术栈详解](#2-前端技术栈详解)
3. [后端技术栈详解](#3-后端技术栈详解)
4. [AI/Agent 技术栈详解](#4-aitagent-技术栈详解)
5. [RAG 检索增强生成详解](#5-rag-检索增强生成详解)
6. [基础设施与运维技术](#6-基础设施与运维技术)
7. [核心业务流程图解](#7-核心业务流程图解)
8. [新手学习路线](#8-新手学习路线)

---

## 1. 项目整体概览

### 1.1 项目是什么？

**安心保** 是一个「保险商城 + AI 智能保险顾问」的教学演示项目，包含两部分：

```
┌─────────────────────────────────────────────────────────────┐
│                        用户视角                              │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   ┌──────────────┐         ┌──────────────────────┐        │
│   │ 保险商城      │         │  AI 智能保险顾问       │        │
│   │ - 浏览产品    │ ──────> │ - 聊天咨询            │        │
│   │ - 筛选险种    │  点击   │ - 推荐方案            │        │
│   │ - 查看详情    │  按钮   │ - 条款问答            │        │
│   └──────────────┘         │ - 方案确认 (人工)     │        │
│                            └──────────────────────┘        │
│                                 ▲                           │
│                                 │                           │
│                    ┌────────────┴────────────┐              │
│                    │   后端服务 & 数据库       │              │
│                    └─────────────────────────┘              │
└─────────────────────────────────────────────────────────────┘
```

### 1.2 核心技术组合

| 技术领域 | 技术方案 | 解决的问题 |
|---------|---------|-----------|
| **前端** | React + TypeScript + Ant Design | 构建交互式用户界面 |
| **后端** | FastAPI + Python 异步 | 高性能 API 服务 |
| **AI Agent** | LangGraph + DeepSeek LLM | 意图识别、对话管理、工具调用 |
| **RAG** | MinerU + Milvus + 父子块检索 | 基于保险条款的精准问答 |
| **数据库** | PostgreSQL + Milvus | 业务数据 + 向量检索 |

---

## 2. 前端技术栈详解

### 2.1 React 18

**是什么？**
React 是由 Meta（Facebook）开发的 JavaScript UI 库，使用"组件化"思想构建用户界面。

**在本项目中的作用：**
- 将页面拆分为独立组件：`HomePage.tsx`(商城首页)、`AdvisorPage.tsx`(聊天顾问)、`ApplicationPage.tsx`(投保流程)
- 通过 `useState` 管理状态（如产品信息、聊天消息）
- 通过 `useEffect` 处理副作用（如数据加载）

**代码位置：** `frontend/src/*.tsx`

**简单示例：**
```tsx
// HomePage.tsx 中的状态管理
const [products, setProducts] = useState<Product[]>([]);
const [loading, setLoading] = useState(true);

// 数据加载
useEffect(() => {
  listProducts(category).then(setProducts).finally(() => setLoading(false));
}, [category]);
```

---

### 2.2 TypeScript

**是什么？**
TypeScript 是 JavaScript 的"带类型版本"，为变量、函数参数、返回值标注类型，写错时编辑器会提前报错。

**在本项目中的作用：**
- 定义数据结构：`Product`、`ChatThread`、`PlanInterrupt`
- 防止前后端字段不匹配导致的 bug
- 提供更好的代码提示和重构支持

**代码位置：** `frontend/src/types.ts`

**示例：**
```typescript
// types.ts - 定义保险产品类型
export interface Product {
  id: number;                // 产品 ID
  name: string;              // 产品名称
  category: 'medical' | ...; // 只能是指定枚举值
  min_premium: number;       // 最低保费
  highlights: string[];      // 亮点列表
}
```

---

### 2.3 Vite

**是什么？**
新一代前端构建工具，负责启动开发服务器、热更新、打包生产文件。

**在本项目中的作用：**
- `npm run dev`: 启动本地开发服务器（5173 端口）
- 开发时自动把 `/api` 请求代理到后端 `127.0.0.1:8001`，避免跨域问题
- `npm run build`: 生成可部署的 `dist/` 静态文件

**配置位置：** `frontend/vite.config.ts`

```typescript
export default defineConfig({
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8001', // 代理到后端
        changeOrigin: true,
      },
    },
  },
});
```

---

### 2.4 Ant Design 5 (antd)

**是什么？**
蚂蚁集团开源的企业级 React 组件库，提供现成的 UI 组件。

**在本项目中的作用：**
- 登录弹窗：`AuthModal.tsx`
- 产品卡片：`ProductCard.tsx`
- 会话侧边栏：`AdvisorPage.tsx` 中的线程列表
- 方案确认卡片：`PlanInterruptCard` 组件
- 条款原文抽屉：`Drawer` 组件

**代码位置：** `frontend/src/*.tsx`

**使用示例：**
```tsx
import { Button, Modal, Drawer } from 'antd';

// 登录按钮
<Button type="primary" icon={<LoginOutlined />} onClick={openAuth}>
  登录
</Button>

// 弹窗
<Modal open={selectedProduct !== null} title={product?.name}>
  <p>{product?.description}</p>
</Modal>
```

---

### 2.5 Fetch API + ReadableStream (SSE 客户端)

**是什么？**
浏览器自带的网络请求 API，`ReadableStream` 用于读取"流式响应"。

**在本项目中的作用：**
- 普通接口用 `fetch`：获取产品列表、创建会话
- 聊天接口返回 SSE（服务器推送事件），前端用 `reader.read()` 一段段读取

**代码位置：** `frontend/src/api.ts` 中的 `streamChat` 函数

**工作原理：**
```typescript
// streamChat - 处理服务器推送的流式响应
const reader = response.body.getReader();
while (true) {
  const { value, done } = await reader.read();
  if (done) break;
  buffer += decoder.decode(value, { stream: true });
  // 解析 event:data 格式的事件
  parts.forEach((eventText) => handleSseEvent(eventText, handlers));
}
```

---

### 2.6 localStorage（演示登录）

**是什么？**
浏览器提供的本地键值存储，刷新页面后数据还在。

**在本项目中的作用：**
- 保存"登录用户"信息
- 当前是演示逻辑，直接使用固定用户（heima，用户 ID 为 1）

**代码位置：** `frontend/src/auth.ts`

```typescript
// 保存会话
export function saveSession(session: AuthSession): void {
  localStorage.setItem('auth_session', JSON.stringify(session));
}

// 读取会话
export function readSession(): AuthSession | null {
  const data = localStorage.getItem('auth_session');
  return data ? JSON.parse(data) : null;
}
```

---

## 3. 后端技术栈详解

### 3.1 Python 3.14

**是什么？**
Python 是一种易读易学的编程语言，3.14 是本项目使用的版本。

**在本项目中的作用：**
- 编写 FastAPI 服务
- 实现 AI Agent 和 RAG 流程
- 操作数据库

**代码位置：** `agent-service/app/`

---

### 3.2 FastAPI

**是什么？**
高性能 Python Web 框架，用类型注解声明接口，自动生成 API 文档。

**在本项目中的作用：**
- 提供 RESTful 接口：`/products`、`/chat`、`/insurance-plans`
- 依赖注入：为每个请求创建数据库会话
- 自动生成 Swagger 文档：访问 `http://127.0.0.1:8001/docs`

**核心文件：** `agent-service/app/main.py`

**示例：**
```python
from fastapi import FastAPI, Depends

app = FastAPI()

# GET /api/v1/products
@app.get("/api/v1/products")
async def list_products(
    category: str | None = None,
    session: AsyncSession = Depends(get_session),
):
    service = ProductService(session)
    products = await service.list_by_category(category)
    return products
```

---

### 3.3 Uvicorn

**是什么？**
ASGI 服务器，负责监听端口、接收 HTTP 请求并交给 FastAPI 处理。

**在本项目中的作用：**
- 运行后端服务（默认端口 8001）

**启动命令：** `uvicorn app.main:app --host 127.0.0.1 --port 8001`

---

### 3.4 Pydantic 2 + pydantic-settings

**是什么？**
- Pydantic：用 Python 类定义数据结构，自动做类型校验
- pydantic-settings：从环境变量或 `.env` 文件读取配置

**在本项目中的作用：**
- 定义接口请求/响应结构
- 加载数据库、模型、Milvus 配置

**配置位置：** `agent-service/app/core/config.py`

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    app: AppSettings       # 应用配置
    db: DatabaseSettings   # 数据库配置
    llm: LLMSettings       # 大模型配置
    rag: RAGSettings       # RAG 配置

settings = Settings()
```

---

### 3.5 SSE (Server-Sent Events)

**是什么？**
一种"服务器持续向前端推送文本"的 HTTP 技术，适合大模型逐字输出。

**在本项目中的作用：**
`POST /api/v1/chat` 返回事件流，事件类型包括：

| 事件类型 | 说明 |
|---------|------|
| `message` | AI 回复的文本片段 |
| `additional_info` | 产品、条款引用等附加信息 |
| `interrupt` | 需要用户确认方案的通知 |
| `done` | 本次流结束 |
| `error` | 错误提示 |

**代码位置：** `agent-service/app/modules/chat/service.py`

---

### 3.6 分层架构设计

**是什么？**
常见的后端代码组织方式，每层只做一件事：

| 层级 | 职责 | 本项目的对应文件 |
|-----|------|----------------|
| **Router** | 解析 HTTP 请求、返回响应 | `router.py` |
| **Service** | 写业务规则（权限、状态推导） | `service.py` |
| **Repository** | 拼 SQL、访问数据库 | `repository.py` |
| **Model** | 定义数据库表对应的 Python 类 | `models.py` |

**好处：** 职责清晰，改数据库不影响接口，改业务不影响路由

**示例：** `insurance_plan` 模块的结构
```
insurance_plan/
├── models.py      # ORM 模型定义
├── schemas.py     # 请求/响应数据结构
├── repository.py  # 数据库操作
├── service.py     # 业务逻辑
└── router.py      # HTTP 接口
```

---

## 4. AI/Agent 技术栈详解

### 4.1 大语言模型（LLM）与 DeepSeek

**是什么？**
LLM（Large Language Model）是能理解和生成自然语言的 AI 模型。DeepSeek 是国内的大模型服务。

**在本项目中的作用：**
- 判断用户意图（闲聊 vs 保险咨询）
- 生成闲聊回复
- 理解保险需求、调用工具、组织推荐理由
- 清洗 MinerU 解析出来的 Markdown

**配置位置：** `agent-service/app/core/config.py`

```python
class LLMSettings(BaseSettings):
    api_key: str          # DeepSeek API Key
    chat_model: str = "deepseek-v4-flash"
    base_url: str = "https://api.deepseek.com"
```

---

### 4.2 LangChain

**是什么？**
构建大模型应用的开发框架，统一不同模型厂商的调用方式，并提供 Tool、结构化输出等能力。

**在本项目中的作用：**
- `init_chat_model(...)`: 统一创建聊天模型
- `with_structured_output(RouteResult)`: 让模型按固定结构输出意图
- `@tool`: 把普通 Python 函数变成模型可调用的工具

**代码位置：** `agent-service/app/agents/`

---

### 4.3 LangGraph

**是什么？**
LangChain 团队推出的"用图编排 Agent 工作流"的框架。图由节点（Node）和边（Edge）组成，状态（State）在节点之间传递。

**在本项目中的作用：**
- **主图 (`orchestrator.py`)**：先进入 `route` 节点识别意图，再跳转到不同子图
- **闲聊子图 (`chitchat.py`)**：处理与保险无关的闲聊
- **保险顾问子图 (`insurance_advisor.py`)**：可调用三个工具的 Agent
- **`interrupt`**: 在保存方案前暂停工作流，等用户点击确认后继续

**主图结构：**
```
START → route(意图识别) → chitchat / recommendation_plan / claim / human_handoff / fallback → END
```

**代码位置：** `agent-service/app/agents/orchestrator.py`

---

### 4.4 Agent 工具（Tools）

**是什么？**
Agent 本身只会"说话"，真正查数据要靠工具。工具是 Agent 可调用的函数。

**在本项目中的三个工具：**

| 工具名 | 作用 | 代码位置 |
|-------|------|---------|
| `query_candidate_products` | 按险种、预算查询候选产品 | `tools.py` |
| `query_product_clause` | 用 RAG 检索指定产品的条款 | `tools.py` |
| `save_insurance_plan` | 用户确认后把方案写入数据库 | `tools.py` |

**工具示例：**
```python
@tool
async def query_candidate_products(
    categories: list[str],
    premium_min: Decimal | None = None,
) -> list[dict]:
    """根据险种和保费条件查询可用于推荐的候选保险产品"""
    async with AsyncSessionFactory() as session:
        service = ProductService(session)
        products = await service.list_candidates(categories, premium_min)
    return jsonable_encoder(products)
```

---

### 4.5 意图识别（Intent Router）

**是什么？**
先判断用户这句话属于哪类业务，再交给对应流程。

**在本项目中的策略：**
- **规则优先**: "你好"、"谢谢"、"再见"等直接返回固定回复
- **模型兜底**: 其余消息交给 DeepSeek，输出 `recommendation_plan`、`claim`、`chitchat` 等

**代码位置：** `agent-service/app/agents/intent_router.py`

---

## 5. RAG 检索增强生成详解

### 5.1 RAG 是什么？

**问题背景：**
大模型的训练数据里没有你公司的保险条款。直接问它，它会编造（叫"幻觉"）。

**RAG 的思路：**
先去资料库查资料，再把查到的资料交给模型，让模型**根据资料回答**。

**通俗比喻：**
闭卷考试容易瞎写，开卷考试可以翻书。RAG 就是给模型配了一本可检索的"书"。

---

### 5.2 MinerU

**是什么？**
文档解析工具，专门把 PDF（尤其是带表格的 PDF）转成 Markdown。

**在本项目中的作用：**
把 `data/raw/kb/` 下的保险条款 PDF 转成文本。

**代码位置：** `agent-service/app/rag/pipeline.py` 中的 `_parse_and_optimize`

---

### 5.3 文本切分（Parent-Child Chunking）

**是什么？**
把长文档切成小块，方便检索。本项目用"父子块"策略：

| 块类型 | 切分方式 | 存储位置 | 用途 |
|-------|---------|---------|------|
| **父块** | 按 Markdown 标题切 | PostgreSQL | 保留完整章节，供展示答案 |
| **子块** | 按长度 500 字切 | Milvus | 精确检索 |

**为什么这样做？**
检索时用小块（更精准），返回答案时用大块（上下文更完整）。

**代码位置：** `agent-service/app/rag/pipeline.py` 中的 `_chunk`

---

### 5.4 Ollama + qwen3-embedding:0.6b

**是什么？**
- Ollama：在本机运行开源模型的工具
- Embedding（嵌入）模型：把文字转换成数字向量，语义相近的文字向量也相近

**在本项目中的作用：**
把子块和用户问题转成 1024 维向量，供 Milvus 做相似度检索。

**配置要求：**
```bash
ollama pull qwen3-embedding:0.6b
ollama serve
```

---

### 5.5 Milvus 3 + 混合检索 + 重排

**是什么？**
- Milvus：开源向量数据库，专门存储和检索向量
- 混合检索：同时使用"稠密向量检索（语义）"和"稀疏 BM25 检索（关键词）"
- 重排（Rerank）：对初步召回的结果再精排一次，提高准确性

**在本项目中的作用：**
- `insurance_collection` 集合同时存 `dense` 和 `sparse` 两个向量字段
- 查询时过滤指定产品
- 使用阿里 DashScope 的 `gte-rerank-v2` 模型做重排

**代码位置：** `agent-service/app/rag/retriever.py`

---

### 5.6 引用编号（ref-001）

**是什么？**
给每个检索到的条款片段编号，要求模型在回答里引用编号。

**在本项目中的作用：**
- 工具返回 `{"ref-001": {"content": ..., "clause_name": ...}}`
- 前端把正文中的 `[ref-001]` 变成可点击角标，点击查看条款原文

**代码位置：**
- 后端：`agents/tools.py` 中的 `query_product_clause`
- 前端：`AdvisorPage.tsx` 中的 `MarkdownMessage` 组件

---

## 6. 基础设施与运维技术

### 6.1 PostgreSQL 16

**是什么？**
开源关系型数据库，用表、行、列存储结构化数据。

**在本项目中的作用：**
- 保存保险产品、聊天会话、保险方案、用户信息
- 存储 RAG 的父知识块全文

**部署位置：** `deploy/docker-compose.yml` 中的 `postgres` 服务

**建表脚本：** `deploy/postgres/init/01-init-biz-schema.sql`、`02-init-agent-schema.sql`

---

### 6.2 SQLAlchemy 2.0（异步 ORM）

**是什么？**
Python 最流行的 ORM 库，让你用 Python 对象操作数据库，不用手写大量 SQL。

**在本项目中的作用：**
- 定义 `Product`、`ChatThread`、`InsurancePlan` 等模型
- 用 `select()` 查询数据，用事务管理写入

**代码位置：** `agent-service/app/modules/*/models.py`

**示例：**
```python
from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

class InsurancePlan(Base):
    __tablename__ = "insurance_plans"
    id: Mapped[UUID] = mapped_column(PG_UUID, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    items: Mapped[list["InsurancePlanItem"]] = relationship(back_populates="plan")
```

---

### 6.3 asyncpg + 连接池

**是什么？**
- asyncpg: PostgreSQL 的异步驱动
- 连接池：复用数据库连接，避免每次请求都重新建立连接

**在本项目中的作用：**
FastAPI 是异步框架，使用异步驱动可以让等待数据库时去处理其他请求。

**配置位置：** `agent-service/app/infra/database.py`

```python
engine = create_async_engine(
    DATABASE_URL,
    pool_size=5,        # 常驻连接数
    max_overflow=10,    # 溢出临时连接数
    pool_recycle=1800,  # 连接回收时间
)
```

---

### 6.4 LangGraph Checkpointer

**是什么？**
LangGraph 提供的"存档"机制，把每一步工作流状态保存到数据库。

**在本项目中的作用：**
- 每个聊天会话对应一个 `thread_id`
- 消息历史、当前工作流、引用信息都自动存进 PostgreSQL
- 刷新页面后可以恢复完整历史

**代码位置：** `agent-service/app/infra/checkpointer.py`

---

### 6.5 Docker + Docker Compose

**是什么？**
- Docker：把应用及运行环境打包成"容器"
- Docker Compose：用 YAML 文件一次启动多个容器

**在本项目中的作用：**
一键启动 PostgreSQL、Milvus 及其依赖（etcd、MinIO）和可视化管理工具 Attu。

**配置文件：** `deploy/docker-compose.yml`

**启动命令：**
```bash
docker compose -f deploy/docker-compose.yml up -d
```

**容器清单：**
| 容器 | 作用 | 端口 |
|-----|------|------|
| postgres | 关系型数据库 | 5432 |
| milvus | 向量数据库 | 19530 |
| etcd | Milvus 元数据存储 | 内部 |
| minio | Milvus 对象存储 | 9000 |
| attu | Milvus 管理界面 | 3000 |

---

### 6.6 uv

**是什么？**
Rust 编写的 Python 包管理工具，速度快。

**在本项目中的作用：**
安装后端依赖、运行脚本。

**常用命令：**
```bash
cd agent-service
uv sync                 # 安装依赖
uv run python -m app.main
```

---

## 7. 核心业务流程图解

### 7.1 浏览保险商城流程

```
用户打开首页
    ↓
Frontend: HomePage.tsx
    ↓
HTTP GET /api/v1/products?category=all
    ↓
Backend: product/router.py → service.py → repository.py
    ↓
SQL: SELECT * FROM products WHERE status='active'
    ↓
PostgreSQL 返回数据
    ↓
Frontend 渲染产品卡片网格
```

---

### 7.2 一次聊天请求的完整链路

```
① 用户在 AdvisorPage.tsx 输入消息
    ↓
② Frontend: streamChat() POST /api/v1/chat
    Body: { thread_id, message }
    Header: x-user-id: 1
    ↓
③ Backend: ChatService 校验会话属于当前用户
    ↓
④ 读取 LangGraph 快照，检查是否有未处理的方案确认
    ↓
⑤ 把消息交给主图 astream_events()
    ↓
⑥ route 节点识别意图
    ├─ 闲聊 → chitchat 子图 → 生成回复
    └─ 保险咨询 → recommendation_plan 子图
           ├─ 查询候选产品（工具）
           ├─ 查询条款（工具 → RAG → Milvus）
           └─ 保存方案（工具 → interrupt 暂停）
    ↓
⑦ 每一步产生的文本/附加信息/中断，被转换为 SSE 事件
    ↓
⑧ Frontend 逐段渲染；遇到 interrupt 显示确认卡片
    ↓
⑨ 用户点击确认后，再次 POST /api/v1/chat，body 改为 { decision }
    LangGraph 从暂停处继续执行
```

---

### 7.3 条款问答（RAG）流程

```
用户提问："XX 产品的等待期是多久？"
    ↓
Agent 调用 query_product_clause(query, k, product_id)
    ↓
Retriever 在 Milvus 中按 product_id 过滤
    ↓
稠密向量检索 + 稀疏 BM25 检索 → 召回候选子块
    ↓
gte-rerank-v2 对候选子块重排
    ↓
取子块的 parent_id，去 PostgreSQL 查完整父块
    ↓
工具把父块内容编号为 ref-001、ref-002…
    ↓
通过自定义事件 SSE 推给前端，并作为工具结果返回给模型
    ↓
模型根据条款内容组织回答，并在事实后标注引用编号
    ↓
前端渲染角标，点击后在抽屉中查看原文，并高亮相关段落
```

---

### 7.4 推荐方案与确认（Human-in-the-loop）

```
① 模型通过对话收集用户画像（年龄、职业、预算、关注险种）
    ↓
② 调用 query_candidate_products 查询候选产品
    ↓
③ 模型挑选组合，输出 InsurancePlanCreate 结构
    ↓
④ 调用 save_insurance_plan
    工具内部执行 interrupt(...),工作流暂停
    ↓
⑤ Frontend 收到 interrupt 事件，展示方案卡片
    ↓
⑥ 用户点击"确认保存"或"继续调整"
    ↓
⑦ 确认 → Command(resume={"action": "approve"}) 继续
    写入 insurance_plans 和 insurance_plan_items 表
    ↓
⑧ 拒绝 → 返回取消原因，模型继续调整方案
```

---

## 8. 新手学习路线

### 推荐学习顺序

1. **HTML / CSS / JavaScript 基础** → 能看懂页面
2. **React + TypeScript** → 从 `HomePage.tsx` 开始，理解组件、状态（`useState`）、副作用（`useEffect`）
3. **HTTP 与 REST** → 理解 GET / POST / PATCH / DELETE，以及请求头、JSON
4. **Python 基础 + FastAPI** → 从 `product` 模块看「路由 → 服务 → 仓储」三层
5. **SQL 与 SQLAlchemy** → 对照 `models.py` 和数据库表理解 ORM
6. **LangChain / LangGraph** → 先看 `intent_router.py`，再看 `orchestrator.py` 的图结构
7. **RAG** → 按 `pipeline.py`（写入）和 `retriever.py`（查询）两条线阅读
8. **Docker** → 理解 `docker-compose.yml` 为什么要启动这么多容器

---

## 术语速查表

| 术语 | 通俗解释 |
|-----|---------|
| LLM | 大语言模型，能理解和生成自然语言的 AI |
| Prompt | 提示词，发给模型的指令或上下文 |
| Token | 模型处理文本的基本单位，可理解为"字/词片段" |
| Embedding | 把文字转换成数字向量，语义越近向量越近 |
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

## 快速上手

如果你只想快速体验：

```bash
# 1. 启动 Docker 基础设施
docker compose -f deploy/docker-compose.yml up -d

# 2. 配置后端环境变量（agent-service/.env）
# 填入你的 DeepSeek API Key 和 MinerU Token

# 3. 启动后端
cd agent-service
uv sync
uv run python -m app.main

# 4. 启动前端（新终端）
cd frontend
npm install
npm run dev

# 5. 打开 http://localhost:5173 → 登录 → 让顾问帮我选
```

---

> **提示:** 本项目的代码注释详尽，建议边读本文档边查看对应代码。遇到问题可以先看本文档的对应章节，大部分疑惑都会有解答。祝学习愉快！
