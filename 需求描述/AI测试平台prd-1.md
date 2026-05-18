AI 测试平台产品需求说明书（PRD）
文档版本	1.0
创建日期	2026-05-15
作者	AI 测试平台架构组
适用场景	团队从 0 到 1 构建智能测试中台
技术基线	Python 3.12.2, FastAPI, React 19, Ant Design 6, LangChain
1. 产品概述
1.1 产品定位
面向质量工程团队的一站式智能测试中台，融合 项目管理、需求追踪、用例管理、接口/UI 自动化、知识库、AI 智能体，用 AI 替代重复性测试设计工作，提升测试效率与覆盖度。

1.2 目标用户
测试开发工程师

手工测试工程师

QA Leader / 项目经理

DevOps 工程师

1.3 核心价值
AI Native：从需求分析、用例生成、脚本编写到缺陷分析，全链路 AI 加持

全类型自动化：HTTP 接口 + Web UI 双引擎，统一管理调度

知识沉淀：知识库 + RAG 检索，测试经验可复用

多租户权限：组织管理 + RBAC 权限 + API Key，适配企业级使用

2. 技术栈总览
2.1 后端
层次	技术	版本要求
Web 框架	FastAPI	≥0.115.0
ASGI 服务器	Uvicorn + Gunicorn	≥0.30.0
数据校验	Pydantic v2	≥2.8.0
ORM	SQLAlchemy 2.0 (async)	≥2.0.30
数据库迁移	Alembic	≥1.13.0
异步任务	Celery + Redis	≥5.4.0
认证	python-jose + passlib	≥3.3.0
WebSocket	FastAPI 内置	-
对象存储	MinIO (S3兼容)	-
2.2 前端
层次	技术	版本要求
核心框架	React	19
语言	TypeScript	5.5+
UI 库	Ant Design 6 (cssVar模式)	6.x
脚手架	Ant Design Pro v6 + Umi Max v4	-
数据请求	TanStack Query (React Query) v5	-
状态管理	Zustand v5	-
构建工具	utoopack (Turbopack)	-
AI 交互组件	Ant Design X	-
代码编辑器	Monaco Editor	-
2.3 AI 与智能体
层次	技术	版本要求
LLM 应用框架	LangChain v1.0+	≥1.0.0
智能体编排	LangGraph v1.1+	≥1.1.0
MCP 集成	fastmcp / mcp	-
RAG	Qdrant + LangChain RAG	-
UI 自动化	Playwright (Python)	≥1.48.0
2.4 数据存储
数据库	用途
PostgreSQL 16	核心业务数据
Redis 7	缓存、队列
Qdrant	知识库向量检索
MinIO	报告、附件存储
3. 功能需求
3.1 用户与权限
多用户注册与登录（JWT 认证）

RBAC 权限模型（用户 - 角色 - 权限）

组织架构管理（树形结构，支持部门/子部门）

API Key 生成与管理（用于外部工具接入）

系统设置（密码修改、系统参数、数据备份）

3.2 项目管理
项目 CRUD，关联组织

项目成员管理（多对多关系）

项目仪表盘（用例数、执行率、通过率趋势）

3.3 需求管理
需求 CRUD，关联项目

需求状态流转（新建→评审→实现→关闭）

支持文本/文件两种来源

需求关联测试用例，形成追溯矩阵

3.4 用例管理
用例 CRUD，支持多步骤（JSON 存储）

批量导入/导出（Excel / CSV）

用例分类（按项目、模块、标签）

用例与需求、执行的追溯关系

3.5 接口自动化测试
HTTP 接口用例定义（URL、方法、Headers、Body、断言）

执行引擎（异步，支持前后置脚本）

测试套件管理，批量执行

实时执行日志推送（WebSocket）

测试报告生成（HTML/Markdown 导出）

3.6 UI 自动化测试
UI 用例脚本定义（Playwright Python 脚本）

Monaco Editor 在线编辑，版本管理

执行引擎（Celery 异步，自动录屏/截图）

执行记录与回放视频查看

3.7 知识库管理
知识库与文档管理（上传、分类、预览）

文档自动向量化（嵌入→Qdrant）

RAG 检索接口，供 AI 智能体调用

3.8 AI 智能体（LLM 配置中心）
多厂商 LLM 管理（OpenAI、Azure、Ollama 等）

MCP 服务配置与连通测试

可配置 Skill（提示词模板 + 输入/输出 Schema）

AI 对话测试页面（流式 SSE，Ant Design X）

3.9 AI 生成能力
需求 → 测试用例自动生成（LangGraph 工作流）

用例步骤 → Playwright 脚本自动生成

测试结果失败分析（AI 根因分析）

3.10 数据大盘
项目维度质量统计图表

用例执行通过率趋势

AI 生成用例占比统计

4. 迭代计划（10 个阶段）
阶段	目标	核心产出
1	项目脚手架与前后端联通	项目骨架、健康检查
2	用户认证与权限基础	登录注册、JWT、RBAC
3	系统设置模块	用户/角色/组织/Key 管理
4	项目管理 + 需求管理	CRUD 接口、前后端页面
5	用例管理 + 知识库管理	用例 CRUD、文档上传
6	LLM 模型配置	厂商/MCP/Skill 配置、AI 对话
7	AI 智能体核心	需求→用例生成工作流
8	接口自动化测试	接口执行引擎、套件、报告
9	UI 自动化测试	Playwright 引擎、录像/截图
10	集成联调、系统完善、部署	追溯链路、Dashboard、Docker 化
每个阶段均产出可独立部署和验证的增量，便于 AI 辅助编程逐步推进。

5. 非功能性需求
安全性：密码 bcrypt 加密，API Key 加密存储，JWT 过期刷新，HTTPS 传输

性能：测试执行异步化，结果实时推送，数据库连接池

可用性：前端响应式，支持常见浏览器（Chrome/Edge/Firefox 最新版）

可观测性：结构化日志（structlog）+ 请求追踪 ID + Sentry 错误监控

部署：提供 Docker Compose 一键启动开发环境，生产环境可扩展至 Kubernetes

6. 架构图
text
┌─────────────────────────────────────────────────────────────────┐
│                         前端展示层                                │
│   React 19 + Ant Design Pro v6 + Umi Max v4 + TypeScript        │
│   登录 | 仪表盘 | 项目管理 | 需求 | 用例 | 接口测试 | UI测试       │
│   AI工作台 | 知识库 | 系统设置 | MCP配置 | SKILLS配置             │
└─────────────────────────────────────────────────────────────────┘
                              │ HTTPS + WebSocket
┌─────────────────────────────────────────────────────────────────┐
│                         API 网关层                                │
│                FastAPI + Uvicorn + JWT/OAuth2                     │
│               RESTful API + WebSocket 实时通信                    │
└─────────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────────┐
│                         核心服务层                                │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────────┐   │
│  │ 用户服务  │ │ 项目服务  │ │ 测试引擎  │ │  AI 智能体服务    │   │
│  │ 认证/权限 │ │ 需求管理  │ │ 接口/UI   │ │ LangChain+Graph  │   │
│  └──────────┘ └──────────┘ └──────────┘ └──────────────────┘   │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────────┐   │
│  │ 报告服务  │ │ 知识库服务 │ │ LLM服务  │ │  Celery 任务队列  │   │
│  │ 统计/导出 │ │ RAG 检索  │ │ MCP/Skill│ │  异步执行/调度    │   │
│  └──────────┘ └──────────┘ └──────────┘ └──────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────────┐
│                         数据存储层                                │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────────┐   │
│  │PostgreSQL│ │  Redis   │ │  Qdrant  │ │     MinIO        │   │
│  │ 业务数据  │ │缓存/队列  │ │向量检索  │ │  文件/报告存储    │   │
│  └──────────┘ └──────────┘ └──────────┘ └──────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
7. 风险与应对
风险	应对措施
LLM 生成质量不稳定	引入 Skill 模板约束、人工审核环节、LangGraph 重试机制
测试脚本执行安全	沙箱执行、脚本内容扫描、资源限制（容器）
大数据量性能瓶颈	异步任务拆分、ClickHouse 冷热分离（后期）
多厂商 LLM 适配	统一 LLM 抽象层，基于 LangChain ChatModel 接口
8. 附录
8.1 Python 完整依赖清单（requirements.txt）
txt
fastapi>=0.115.0,<1.0.0
uvicorn[standard]>=0.30.0
gunicorn>=22.0.0
python-multipart>=0.0.9
sse-starlette>=2.0.0
pydantic>=2.8.0,<3.0.0
pydantic-settings>=2.4.0
sqlalchemy[asyncio]>=2.0.30,<3.0.0
asyncpg>=0.29.0
alembic>=1.13.0
psycopg2-binary>=2.9.9
redis>=5.0.0
celery>=5.4.0
python-jose[cryptography]>=3.3.0
passlib[bcrypt]>=1.7.4
httpx>=0.27.0
langchain>=1.0.0
langgraph>=1.1.0
langchain-openai>=0.2.0
openai>=1.50.0
tiktoken>=0.7.0
qdrant-client>=1.10.0
playwright>=1.48.0
minio>=7.2.0
python-docx>=1.1.0
openpyxl>=3.1.0
pytest>=8.0.0
pytest-asyncio>=0.23.0
sentry-sdk[fastapi]>=2.0.0
prometheus-fastapi-instrumentator>=7.0.0
python-dotenv>=1.0.0
loguru>=0.7.0
typer>=0.12.0
rich>=13.0.0
websockets>=13.0
8.2 前端核心依赖（package.json 关键片段）
json
{
  "dependencies": {
    "@ant-design/pro-components": "^3.0.0",
    "@ant-design/x": "^1.0.0",
    "antd": "^6.0.0",
    "react": "^19.0.0",
    "react-dom": "^19.0.0",
    "@umijs/max": "^4.0.0",
    "@tanstack/react-query": "^5.0.0",
    "@tanstack/react-router": "^1.0.0",
    "zustand": "^5.0.0",
    "monaco-editor": "^0.50.0",
    "motion": "^1.0.0"
  },
  "devDependencies": {
    "typescript": "^5.5.0",
    "@biomejs/biome": "^1.9.0",
    "tailwindcss": "^4.0.0"
  }
}