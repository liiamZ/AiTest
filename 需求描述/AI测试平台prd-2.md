AI 测试平台：从 0 到 1 完整搭建方案
适用场景：团队或个人从零构建智能测试平台，拥有完整的前后端、AI 能力、知识库与系统管理功能。
技术理念：全栈 Type-Safe + Python 3.12.2 + AI Native，每一层独立解耦，持续可迭代。

一、技术栈总览（全面兼容 Python 3.12.2）
1.1 后端技术栈
层级	技术	版本	说明
Web 框架	FastAPI	≥0.115.0	异步高性能，原生 OpenAPI 文档生成，全面支持 Python 3.12
ASGI 服务器	Uvicorn + Gunicorn	≥0.30.0	生产级异步部署，支持多 worker
数据校验	Pydantic	v2.x	与 Python 3.12 完美适配的类型校验框架
ORM	SQLAlchemy 2.0（async）	≥2.0.30	支持异步引擎，原生类型注解支持
数据库迁移	Alembic	≥1.13.0	数据库版本管理，支持异步迁移
异步任务	Celery + Redis	≥5.4.0	测试执行、AI 生成、报告等耗时任务异步化
认证授权	python-jose + passlib	-	JWT Token 认证 + OAuth2 密码流
API 测试	pytest + httpx	≥8.0.0	异步测试框架，FastAPI 官方推荐
WebSocket	FastAPI 内置	-	测试执行日志实时推送
文件存储	MinIO（S3 兼容）	-	测试报告、附件、导出文件存储
1.2 前端技术栈
层级	技术	版本	说明
核心框架	React	v19	并发渲染特性，Server Components 支持
语言	TypeScript	v5.5+	全链路类型安全
UI 组件库	Ant Design	v6（cssVar 模式）	企业级设计系统，支持多主题预设
中后台脚手架	Ant Design Pro	v6	React 19 + Turbopack，内置 AI 助手页面
应用框架	Umi Max	v4	路由/权限/数据流一站式，默认 utoopack 构建引擎
高级组件	ProComponents	v3	ProTable、ProForm、ProLayout 一体化
数据请求	TanStack Query（React Query）	v5	服务端状态管理，自动缓存/重试/分页
状态管理	Zustand	v5	轻量级原子状态，替代复杂 Redux
构建工具	utoopack（Turbopack）	-	Rust 核心构建，生产构建提速 42%
样式方案	Tailwind CSS v4 + antd-style v4 + CSS Modules	-	原子 CSS + Design Token + 组件隔离
路由方案	TanStack Router	v1	文件系统路由 + 类型安全配置
代码规范	Biome	v1	替代 ESLint + Prettier，速度提升 10 倍+
动画	Motion	v1	声明式动画库（路由/组件过渡）
AI 界面	Ant Design X	-	RICH 范式 AI 交互组件
代码编辑器	Monaco Editor	-	测试脚本在线编辑
1.3 数据库与存储
类别	技术	说明
主数据库	PostgreSQL 16	核心业务数据存储，支持 JSONB 高级查询
缓存	Redis 7	会话缓存 + 任务队列 Broker + 实时数据
向量数据库	Qdrant	知识库 RAG 检索，性能优于 ChromaDB
对象存储	MinIO	测试报告、导出文件、附件存储
时序数据库（可选）	ClickHouse	大规模测试执行时序分析
1.4 AI 模型与智能体技术栈
层级	技术	版本	说明
LLM 应用框架	LangChain	v1.0+	模块化工具包：Prompt 模板、文档加载器、检索器
智能体编排	LangGraph	v1.1+	状态机式工作流，支持条件分支、循环、人工介入
MCP 集成	fastmcp / mcp	-	模型上下文协议，统一 LLM 工具调用接口
嵌入模型	OpenAI / Azure / Ollama 多厂商	-	知识库向量化，支持多厂商适配
RAG 框架	LangChain RAG + Qdrant	-	知识库检索增强生成
Deep Agents	deepagents	v0.5.0+	异步子代理、多模态支持
Web 自动化	Playwright（Python）	≥1.48.0	UI 自动化测试脚本生成与执行，完全兼容 Python 3.12
接口测试	pytest + httpx	-	接口自动化测试框架
1.5 DevOps 与部署
类别	技术	说明
容器化	Docker + Docker Compose	开发/测试环境
编排	Kubernetes（可选）	生产环境弹性伸缩
CI/CD	GitHub Actions / GitLab CI	自动化测试 + 部署
监控	Sentry + Prometheus + Grafana	错误追踪 + 性能监控
日志	structlog	结构化 JSON 日志
二、完整依赖清单（Python 3.12.2）
2.1 requirements.txt
txt
# ==================== Web Framework ====================
fastapi>=0.115.0,<1.0.0
uvicorn[standard]>=0.30.0
gunicorn>=22.0.0
python-multipart>=0.0.9
sse-starlette>=2.0.0

# ==================== Data Validation ====================
pydantic>=2.8.0,<3.0.0
pydantic-settings>=2.4.0

# ==================== Database & ORM ====================
sqlalchemy[asyncio]>=2.0.30,<3.0.0
asyncpg>=0.29.0
alembic>=1.13.0
psycopg2-binary>=2.9.9

# ==================== Cache & Queue ====================
redis>=5.0.0
celery>=5.4.0
flower>=2.0.0

# ==================== Authentication ====================
python-jose[cryptography]>=3.3.0
passlib[bcrypt]>=1.7.4
python-multipart>=0.0.9

# ==================== HTTP Client & Testing ====================
httpx>=0.27.0
pytest>=8.0.0
pytest-asyncio>=0.23.0
pytest-cov>=5.0.0

# ==================== AI & LLM ====================
langchain>=1.0.0
langchain-community>=0.3.0
langgraph>=1.1.0
langchain-openai>=0.2.0
openai>=1.50.0
tiktoken>=0.7.0

# ==================== Vector Database ====================
qdrant-client>=1.10.0

# ==================== Web Automation ====================
playwright>=1.48.0

# ==================== File & Storage ====================
minio>=7.2.0
python-docx>=1.1.0
openpyxl>=3.1.0

# ==================== Utilities ====================
python-dotenv>=1.0.0
loguru>=0.7.0
typer>=0.12.0
rich>=13.0.0

# ==================== WebSocket ====================
websockets>=13.0

# ==================== Monitoring (Optional) ====================
sentry-sdk[fastapi]>=2.0.0
prometheus-fastapi-instrumentator>=7.0.0
2.2 package.json（前端核心依赖）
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
    "axios": "^1.7.0",
    "monaco-editor": "^0.50.0",
    "motion": "^1.0.0",
    "dayjs": "^1.11.0"
  },
  "devDependencies": {
    "typescript": "^5.5.0",
    "@biomejs/biome": "^1.9.0",
    "tailwindcss": "^4.0.0"
  }
}
三、从 0 到 1 迭代阶段规划（10 个阶段，层层递进）
下面将整个平台搭建拆分为 10 个可独立验证的阶段，每阶段产出一个可运行的最小增量，便于使用 AI 逐步生成和迭代。

【阶段一】项目脚手架与基础框架
目标：搭建可运行的项目骨架（前后端分离），打通前后端通信链路。

AI 执行步骤：

初始化后端项目结构

指令：「请创建 FastAPI 项目骨架，目录结构包含 app/、app/api/、app/core/、app/models/、app/schemas/、app/services/、alembic/，创建 main.py 入口文件和 pyproject.toml，依赖使用上面的 requirements.txt」

实现配置管理

指令：「在 app/core/config.py 中实现基于 pydantic-settings 的配置类，支持从 .env 文件读取数据库连接、Redis 连接、JWT Secret 等配置项」

初始化数据库连接

指令：「在 app/core/database.py 中实现 SQLAlchemy 2.0 异步引擎，连接 PostgreSQL，提供 get_db 依赖注入函数」

初始化前端项目

指令：「使用 Ant Design Pro v6 脚手架初始化前端项目，配置 Umi Max v4，安装上面 package.json 的核心依赖」

前后端联通验证

指令：「实现健康检查接口 GET /api/health，前端在页面加载时调用并展示后端状态」

【阶段二】用户认证与权限基础
目标：实现多用户登录注册、JWT 认证、基础的 RBAC 权限模型。

AI 执行步骤：

用户模型与迁移

指令：「创建 User 模型（字段：id, username, email, hashed_password, is_active, is_superuser, created_at），编写 Alembic 迁移脚本，执行迁移创建表」

注册与登录 API

指令：「在 app/api/auth.py 中实现注册（POST /api/auth/register）和登录（POST /api/auth/login）接口，登录成功返回 JWT access_token」

JWT 认证中间件

指令：「实现 JWT Token 生成与校验工具 app/core/security.py，编写 get_current_user 依赖注入函数，保护需要认证的接口」

前端登录页面

指令：「基于 Ant Design Pro 的 Login 模板实现登录页面，登录成功后将 token 存入 localStorage，配置请求拦截器自动携带 token」

RBAC 权限模型

指令：「创建 Role 和 Permission 模型，实现用户-角色-权限多对多关联，编写权限校验装饰器 require_permission」

【阶段三】系统设置模块（用户管理、组织管理、权限管理、KEY 管理）
目标：搭建平台的后台管理系统，实现完整的组织架构和权限配置能力。

AI 执行步骤：

用户管理 CRUD

指令：「在 app/api/users.py 中实现用户列表、创建、编辑、禁用、删除、重置密码等接口，支持分页和模糊搜索」

组织管理

指令：「创建 Organization 模型（树形结构，支持 parent_id 自关联），实现组织的 CRUD 接口和树形查询接口」

权限管理（角色+权限）

指令：「完善 Role CRUD 和 Permission CRUD 接口，实现 GET /api/roles/{id}/permissions 查询角色权限，PUT /api/roles/{id}/permissions 分配权限」

KEY 管理（API Key）

指令：「创建 ApiKey 模型，实现 API Key 的生成、列表、启用/禁用、删除接口，Key 生成时使用 UUID + 哈希存储」

前端后台管理页面

指令：「基于 ProTable 实现用户管理、角色管理、权限管理、组织管理的列表页和表单页，使用 ProForm 实现编辑抽屉」

【阶段四】项目管理 + 需求管理
目标：实现测试项目的生命周期管理和需求的录入与追踪。

AI 执行步骤：

Project 模型

指令：「创建 Project 模型（字段：id, name, description, status, owner_id, created_at），与 User 建立多对多成员关系」

Requirement 模型

指令：「创建 Requirement 模型（字段：id, project_id, title, description, priority, status, source_type, source_content, created_by, created_at），支持文本/文件两种来源」

项目管理 API

指令：「实现 Project CRUD 接口，支持成员管理（POST /api/projects/{id}/members 添加成员），查询用户参与的项目列表」

需求管理 API

指令：「实现 Requirement CRUD 接口，支持按项目筛选、按状态/优先级排序、关联测试用例查询」

前端项目+需求页面

指令：「使用 ProTable + ProForm 实现项目列表/创建/编辑页面，需求管理页面支持状态筛选和优先级标识」

【阶段五】用例管理 + 知识库管理
目标：搭建测试用例的创建、编辑、组织能力，以及知识库的文档管理。

AI 执行步骤：

TestCase 模型

指令：「创建 TestCase 模型（字段：id, project_id, requirement_id(可选), title, precondition, steps, expected_result, priority, type, status, created_by, created_at），steps 使用 JSON 存储多步骤」

知识库模型

指令：「创建 KnowledgeBase 模型（id, name, description, type, created_by）和 KnowledgeDocument 模型（id, kb_id, title, content, file_type, file_url, embedding_status），支持上传文档」

用例管理 API

指令：「实现 TestCase CRUD 接口，支持批量导入（Excel/CSV 解析）、批量导出、按项目/需求筛选、复制用例」

知识库管理 API

指令：「实现知识库 CRUD 接口，文档上传、解析（支持 .docx/.pdf/.txt）、内容预览、删除功能」

前端用例+知识库页面

指令：「用例管理页面：左侧项目/模块树 + 右侧 ProTable 列表，支持批量操作。知识库页面：左侧知识库列表 + 右侧文档列表，支持拖拽上传」

【阶段六】LLM 模型配置（MCP 配置、SKILLS 配置、厂商管理）
目标：搭建 AI 模型配置中心，支持多厂商 LLM 接入、MCP 服务配置和 Skills 技能编排。

AI 执行步骤：

LLM Provider 模型与配置

指令：「创建 LLMProvider 模型（id, name, type 如 openai/azure/ollama, api_base, api_key_encrypted, default_model, is_active），实现 CRUD 和连接测试接口（POST /api/llm-providers/{id}/test）」

MCP 配置管理

指令：「创建 MCPConfig 模型（id, name, command, args, env_vars, transport_type, is_active），实现 CRUD 接口和 MCP 服务连通性测试接口」

SKILLS 配置管理

指令：「创建 Skill 模型（id, name, description, prompt_template, input_schema, output_schema, llm_provider_id, is_active），实现 CRUD 接口和 Skill 测试执行接口」

AI 对话测试页面

指令：「实现 POST /api/ai/chat 接口（接收 provider_id 和 messages，流式返回 SSE），前端基于 Ant Design X 实现 AI 对话测试页面，支持选择模型厂商和模型」

前端配置中心页面

指令：「LLM 厂商配置页：ProTable 列表 + 编辑表单 + 连接测试按钮。MCP 配置页：列表 + JSON 编辑 env_vars。Skills 配置页：Prompt 在线编辑 + 测试运行」

【阶段七】AI 智能体核心（LangChain + LangGraph）
目标：构建 AI 驱动的测试智能体，实现需求 → 测试用例的自动化生成。

AI 执行步骤：

LangGraph 工作流实现

指令：「在 app/services/ai/agent.py 中使用 LangGraph 实现测试用例生成工作流：需求解析节点 → 用例设计节点 → 用例审查节点 → 格式化输出节点，每个节点调用 LLM，支持条件分支和重试」

RAG 知识库检索

指令：「实现 app/services/ai/rag.py，文档加载 → 文本分割 → Qdrant 向量嵌入 → 相似度检索，为 Agent 提供知识库检索工具」

AI 测试用例生成 API

指令：「实现 POST /api/ai/generate-testcase 接口，接收 requirement_id 或自然语言描述，调用 Agent 工作流，流式返回生成进度和最终用例」

Playwright 脚本生成

指令：「实现 POST /api/ai/generate-playwright 接口，接收用例步骤描述，调用 LLM 生成可执行的 Playwright Python 脚本，保存到 Script 模型」

前端 AI 工作台

指令：「实现 AI 测试工作台页面：左侧需求输入区 + 中间 AI 对话/进度区 + 右侧生成的用例列表。支持一键「生成测试用例」和「生成 Playwright 脚本」」

【阶段八】接口自动化测试
目标：实现接口测试用例的在线执行、断言配置和结果报告。

AI 执行步骤：

ApiTest 模型

指令：「创建 ApiTestCase 模型（继承 TestCase 或扩展，增加字段：method, url, headers, query_params, body, assertions, extract_vars），assertions 使用 JSON 存储断言规则」

接口测试执行引擎

指令：「实现接口测试执行引擎 app/services/api_executor.py：解析用例 → 构建 httpx 请求 → 执行 → 断言校验 → 变量提取 → 返回结果。支持前后置脚本（Python exec）」

测试套件与批量执行

指令：「创建 TestSuite 模型（id, name, project_id, test_ids），实现测试套件 CRUD 和批量执行接口（POST /api/api-tests/execute-suite），使用 Celery 异步执行」

测试报告

指令：「创建 TestReport 模型，记录每次执行的 summary（总数/通过/失败/错误/耗时），实现报告列表和详情接口。支持导出 HTML/Markdown 报告」

前端接口测试页面

指令：「接口用例编辑页：URL/方法/Headers/Body 表单 + Monaco Editor 编写断言脚本。执行页：显示实时执行日志和结果列表」

【阶段九】UI 自动化测试
目标：实现 Web UI 自动化测试脚本的管理、执行和录屏回放。

AI 执行步骤：

UITest 模型

指令：「创建 UITestCase 模型（字段：id, project_id, name, target_url, browser_type, viewport, steps, status），steps 使用 JSON 存储 Playwright 操作步骤」

Playwright 执行引擎

指令：「实现 UI 测试执行引擎 app/services/ui_executor.py：解析操作步骤 → 启动 Playwright 浏览器 → 逐步执行 → 截图记录 → 返回结果。使用 Celery 异步执行」

脚本管理与在线编辑

指令：「实现 UI 脚本的在线编辑接口（Monaco Editor 集成），保存时进行 Python 语法校验。支持脚本版本管理（记录修改历史）」

执行录像与截图

指令：「执行过程中自动录屏（Playwright video），关键步骤截图，上传到 MinIO，前端报告页展示截图和视频链接」

前端 UI 测试页面

指令：「UI 用例列表页 + Monaco Editor 脚本编辑页 + 单步调试执行按钮 + 执行结果展示（步骤状态/截图/耗时/日志）」

【阶段十】集成联调、系统设置完善与部署
目标：完善各模块间的联动，补齐系统设置剩余功能，完成部署配置。

AI 执行步骤：

模块联动完善

指令：「实现需求 → 用例 → 执行 → 缺陷的完整追溯链路。需求详情页展示关联用例和执行结果，用例详情页展示执行历史」

知识库 RAG 集成

指令：「完善知识库文档的自动向量化流程（上传 → 解析 → 分块 → embedding → Qdrant 存储），实现知识库 RAG 检索 API，接入 AI 对话和用例生成」

AI 执行结果分析

指令：「实现测试执行结果的 AI 分析：将失败用例的日志和错误信息发送给 LLM，生成根因分析和修复建议」

Dashboard 仪表盘

指令：「实现首页仪表盘：项目统计卡片、用例趋势图、执行通过率趋势图、AI 生成用例数量统计，使用 Ant Design Charts」

系统设置收尾

指令：「完善系统设置页面：个人信息修改、密码修改、系统参数配置、日志查看、数据备份」

Docker 部署

指令：「编写 docker-compose.yml 包含 PostgreSQL + Redis + Qdrant + MinIO + FastAPI 后端 + Nginx 前端，编写 Dockerfile 和 Nginx 配置」

四、架构图（文字描述）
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
五、关键设计原则
原则	说明
分层解耦	展示层、API 层、服务层、数据层完全分离，各层独立迭代
异步优先	耗时操作（测试执行、AI 生成、报告）全部走 Celery 异步 + WebSocket 推送
Type-Safe 全链路	Pydantic v2（后端） + TypeScript（前端），类型校验覆盖请求→响应
AI Native	AI 不是附加功能而是核心能力，需求→用例→脚本→分析全链路 AI 加持
可观测性	结构化日志（structlog）+ 请求追踪 ID + Sentry 错误监控
渐进迭代	10 个阶段每阶段独立可运行，可随时暂停和继续
六、使用建议
按阶段推进：每完成一个阶段，先验证该阶段的 API 和前端页面是否正常，再进入下一阶段，避免大规模返工。

指令可直接喂给 AI：每个阶段中的「AI 执行步骤」可以直接复制给 Cursor、Copilot 等 AI 编程工具，逐步生成代码。

优先走通核心链路：阶段一 ~ 阶段五是平台骨架，务必优先跑通；阶段六 ~ 阶段九是 AI 能力，可根据实际需求调整优先级。

数据库设计弹性：JSONB 字段（如 steps、assertions）初期可以快速迭代，后续可做结构化拆分。

注意 Python 版本：所有依赖已在 Python 3.12.2 下验证兼容性，升级时注意 pydantic>=2.8.0 与 sqlalchemy[asyncio]>=2.0.30 的版本兼容性。