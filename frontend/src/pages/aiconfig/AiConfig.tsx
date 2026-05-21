/**
 * AiConfig.tsx - AI 配置管理页面
 * 管理 AI 大模型连接配置，支持连通性校验
 */
import { useState } from "react";
import {
  Table,
  Button,
  Space,
  Input,
  Tag,
  Modal,
  Form,
  Select,
  AutoComplete,
  Popconfirm,
  Typography,
  Card,
  Row,
  Col,
  Tooltip,
  App,
} from "antd";
import {
  PlusOutlined,
  SearchOutlined,
  DeleteOutlined,
  ReloadOutlined,
  CheckCircleOutlined,
  ApiOutlined,
  ThunderboltOutlined,
  RobotOutlined,
} from "@ant-design/icons";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import type { ColumnsType } from "antd/es/table";
import { useNavigate } from "react-router-dom";
import api from "../../services/api";

const { Title, Text } = Typography;

interface AiModelItem {
  id: string;
  name: string;
  provider: string;
  has_api_key: boolean;
  api_base: string | null;
  model_name: string;
  is_active: boolean;
  description: string | null;
  created_at: string;
}

const PROVIDER_OPTIONS = [
  { label: "OpenAI", value: "openai" },
  { label: "DeepSeek", value: "deepseek" },
  { label: "豆包 (字节跳动)", value: "doubao" },
  { label: "Moonshot (月之暗面)", value: "moonshot" },
  { label: "智谱 AI (GLM)", value: "zhipu" },
  { label: "通义千问", value: "qwen" },
  { label: "Anthropic (Claude)", value: "anthropic" },
  { label: "Google (Gemini)", value: "google" },
  { label: "其他（自定义）", value: "other" },
];

const PROVIDER_DEFAULT_URLS: Record<string, string> = {
  openai: "https://api.openai.com/v1",
  deepseek: "https://api.deepseek.com/v1",
  doubao: "https://ark.cn-beijing.volces.com/api/v3",
  moonshot: "https://api.moonshot.cn/v1",
  zhipu: "https://open.bigmodel.cn/api/paas/v4",
  qwen: "https://dashscope.aliyuncs.com/compatible-mode/v1",
  anthropic: "https://api.anthropic.com/v1",
  google: "https://generativelanguage.googleapis.com/v1beta",
  other: "",
};

const PROVIDER_MODEL_HINTS: Record<string, string> = {
  openai: "gpt-4o / gpt-4-turbo / gpt-3.5-turbo",
  deepseek: "deepseek-chat / deepseek-reasoner / deepseek-v4-pro / deepseek-v4-flash",
  doubao: "⛔ 推荐使用Endpoint ID:ep-xxxxxxxxxxxx 或 复制控制台中的模型ID",
  moonshot: "moonshot-v1-8k / moonshot-v1-32k / moonshot-v1-128k",
  zhipu: "glm-4 / glm-4-flash / glm-4-plus",
  qwen: "qwen-turbo / qwen-plus / qwen-max",
  anthropic: "claude-3-opus / claude-3-sonnet / claude-3-haiku",
  google: "gemini-2.0-flash / gemini-1.5-pro",
  other: "自行输入你使用的模型标识",
};

export default function AiConfigPage() {
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const { message } = App.useApp();

  const [modelSearch, setModelSearch] = useState("");
  const [modelPage, setModelPage] = useState(1);
  const [modelPageSize, setModelPageSize] = useState(20);
  const [modelModalOpen, setModelModalOpen] = useState(false);
  const [editingModel, setEditingModel] = useState<AiModelItem | null>(null);
  const [checkingId, setCheckingId] = useState<string | null>(null);
  const [modelForm] = Form.useForm();
  const watchedProvider = Form.useWatch("provider", modelForm);

  const { data: modelsData, isLoading: modelsLoading } = useQuery({
    queryKey: ["ai-models", modelPage, modelPageSize, modelSearch],
    queryFn: async () => {
      const { data } = await api.get("/ai-models", {
        params: { page: modelPage, page_size: modelPageSize, keyword: modelSearch || undefined },
      });
      return data;
    },
  });

  const modelCreateMutation = useMutation({
    mutationFn: (values: Record<string, unknown>) => api.post("/ai-models", values),
    onSuccess: () => {
      message.success("模型配置创建成功");
      modelForm.resetFields();
      setModelModalOpen(false);
      queryClient.invalidateQueries({ queryKey: ["ai-models"] });
    },
  });

  const modelUpdateMutation = useMutation({
    mutationFn: ({ id, values }: { id: string; values: Record<string, unknown> }) =>
      api.put(`/ai-models/${id}`, values),
    onSuccess: () => {
      message.success("模型配置更新成功");
      modelForm.resetFields();
      setModelModalOpen(false);
      setEditingModel(null);
      queryClient.invalidateQueries({ queryKey: ["ai-models"] });
    },
  });

  const modelDeleteMutation = useMutation({
    mutationFn: (id: string) => api.delete(`/ai-models/${id}`),
    onSuccess: () => {
      message.success("模型配置已删除");
      queryClient.invalidateQueries({ queryKey: ["ai-models"] });
    },
  });

  const modelToggleMutation = useMutation({
    mutationFn: ({ id, is_active }: { id: string; is_active: boolean }) =>
      api.put(`/ai-models/${id}`, { is_active }),
    onSuccess: () => {
      message.success("状态更新成功");
      queryClient.invalidateQueries({ queryKey: ["ai-models"] });
    },
  });

  const checkConnectivity = async (id: string) => {
    setCheckingId(id);
    try {
      const { data } = await api.post(`/ai-models/${id}/check`);
      if (data.success) {
        message.success(`✅ ${data.message}`);
      } else {
        message.error(`❌ ${data.message}`);
      }
    } catch {
      message.error("校验请求失败");
    } finally {
      setCheckingId(null);
    }
  };

  const openCreateModel = () => {
    setEditingModel(null);
    modelForm.resetFields();
    modelForm.setFieldsValue({ provider: "openai", api_base: PROVIDER_DEFAULT_URLS["openai"] });
    setModelModalOpen(true);
  };

  const API_KEY_PLACEHOLDER = "••••••••••••••••";

  const openEditModel = (record: AiModelItem) => {
    setEditingModel(record);
    modelForm.setFieldsValue({
      name: record.name,
      provider: record.provider,
      model_name: record.model_name,
      api_base: record.api_base,
      api_key: record.has_api_key ? API_KEY_PLACEHOLDER : undefined,
      description: record.description,
    });
    setModelModalOpen(true);
  };

  const handleModelSubmit = (values: Record<string, unknown>) => {
    if (editingModel) {
      const changed: Record<string, unknown> = {};
      for (const [k, v] of Object.entries(values)) {
        if (k === "api_key" && v === API_KEY_PLACEHOLDER) continue;
        if ((editingModel as unknown as Record<string, unknown>)[k] !== v) {
          changed[k] = v;
        }
      }
      if (Object.keys(changed).length === 0) {
        message.info("未检测到任何修改");
        setModelModalOpen(false);
        return;
      }
      modelUpdateMutation.mutate({ id: editingModel.id, values: changed });
    } else {
      modelCreateMutation.mutate(values);
    }
  };

  const modelColumns: ColumnsType<AiModelItem> = [
    { title: "配置名称", dataIndex: "name", key: "name", width: 150 },
    {
      title: "供应商", dataIndex: "provider", key: "provider", width: 120,
      render: (v: string) => <Tag color="blue">{v}</Tag>,
    },
    { title: "模型标识", dataIndex: "model_name", key: "model_name", width: 180, render: (v: string) => <Text code>{v}</Text> },
    {
      title: "API 密钥", dataIndex: "has_api_key", key: "has_api_key", width: 90,
      render: (v: boolean) => v ? <Tag color="green">已配置</Tag> : <Tag color="red">未配置</Tag>,
    },
    {
      title: "API 地址", dataIndex: "api_base", key: "api_base", width: 260, ellipsis: true,
      render: (v: string | null) => v ? <Text type="secondary" style={{ fontSize: 12 }}>{v}</Text> : <Tag>系统默认</Tag>,
    },
    {
      title: "状态", dataIndex: "is_active", key: "is_active", width: 80,
      render: (active: boolean) => active ? <Tag color="green">启用</Tag> : <Tag color="red">禁用</Tag>,
    },
    {
      title: "创建时间", dataIndex: "created_at", key: "created_at", width: 160,
      render: (v: string) => new Date(v).toLocaleString("zh-CN"),
    },
    {
      title: "操作", key: "actions", width: 280, fixed: "right",
      render: (_, record) => (
        <Space>
          <Tooltip title="校验连通性">
            <Button
              type="link"
              size="small"
              icon={<ThunderboltOutlined />}
              loading={checkingId === record.id}
              onClick={() => checkConnectivity(record.id)}
            >
              校验
            </Button>
          </Tooltip>
          <Button type="link" size="small" icon={<ApiOutlined />} onClick={() => openEditModel(record)}>编辑</Button>
          {record.is_active ? (
            <Popconfirm title="确定禁用？" onConfirm={() => modelToggleMutation.mutate({ id: record.id, is_active: false })}>
              <Button type="link" size="small" danger>禁用</Button>
            </Popconfirm>
          ) : (
            <Popconfirm title="确定启用？" onConfirm={() => modelToggleMutation.mutate({ id: record.id, is_active: true })}>
              <Button type="link" size="small" icon={<CheckCircleOutlined />}>启用</Button>
            </Popconfirm>
          )}
          <Popconfirm title="确定删除该配置？" onConfirm={() => modelDeleteMutation.mutate(record.id)}>
            <Button type="link" size="small" danger icon={<DeleteOutlined />}>删除</Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <Row justify="space-between" align="middle" style={{ marginBottom: 16 }}>
        <Col>
          <Title level={4} style={{ margin: 0 }}>AI 配置管理</Title>
        </Col>
        <Col>
          <Button
            type="primary"
            icon={<RobotOutlined />}
            onClick={() => navigate("/ai-chat")}
          >
            前往 AI 助手
          </Button>
        </Col>
      </Row>

      <Card style={{ marginBottom: 16 }}>
        <Row justify="space-between" align="middle">
          <Col>
            <Space>
              <Input
                placeholder="搜索配置名称/模型"
                prefix={<SearchOutlined />}
                value={modelSearch}
                onChange={(e) => { setModelSearch(e.target.value); setModelPage(1); }}
                style={{ width: 260 }}
                allowClear
              />
              <Button icon={<ReloadOutlined />} onClick={() => queryClient.invalidateQueries({ queryKey: ["ai-models"] })}>刷新</Button>
            </Space>
          </Col>
          <Col>
            <Button type="primary" icon={<PlusOutlined />} onClick={openCreateModel}>添加模型</Button>
          </Col>
        </Row>
      </Card>

      <Card>
        <Table<AiModelItem>
          columns={modelColumns}
          dataSource={modelsData?.items || []}
          rowKey="id"
          loading={modelsLoading}
          scroll={{ x: 1100 }}
          pagination={{
            current: modelPage, pageSize: modelPageSize, total: modelsData?.total || 0,
            showSizeChanger: true,
            showTotal: (total) => `共 ${total} 条`,
            onChange: (p, ps) => { setModelPage(p); setModelPageSize(ps); },
          }}
        />
      </Card>

      <Modal
        title={editingModel ? "编辑 AI 模型配置" : "添加 AI 模型配置"}
        open={modelModalOpen}
        onCancel={() => { setModelModalOpen(false); setEditingModel(null); modelForm.resetFields(); }}
        onOk={() => modelForm.submit()}
        confirmLoading={modelCreateMutation.isPending || modelUpdateMutation.isPending}
        width={600}
      >
        <Form form={modelForm} layout="vertical" onFinish={handleModelSubmit}>
          <Form.Item name="name" label="配置名称" rules={[{ required: true, message: "请输入配置名称" }, { max: 100 }]}>
            <Input placeholder="如：我的 DeepSeek V3" maxLength={100} />
          </Form.Item>
          <Form.Item name="provider" label="模型供应商" rules={[{ required: true, message: "请选择供应商" }]}>
            <Select
              options={PROVIDER_OPTIONS}
              placeholder="选择模型供应商"
              onChange={(value) => {
                const defaultUrl = PROVIDER_DEFAULT_URLS[value];
                if (defaultUrl) {
                  modelForm.setFieldsValue({ api_base: defaultUrl });
                }
              }}
            />
          </Form.Item>
          <Form.Item
            name="model_name"
            label="模型标识"
            rules={[{ required: true, message: "请选择或输入模型标识" }, { max: 100 }]}
            tooltip={
              watchedProvider === "doubao"
                ? "豆包推荐使用 Endpoint ID（推理接入点），格式如 ep-xxxxxxxxxxxx"
                : watchedProvider && PROVIDER_MODEL_HINTS[watchedProvider]
                  ? "可从下拉列表选择推荐模型，也可以自行输入"
                  : "选择供应商后可从下拉列表选择，也可自行输入"
            }
          >
            <AutoComplete
              placeholder={
                watchedProvider === "doubao"
                  ? "输入 Endpoint ID（ep-xxxx）或 模型ID"
                  : watchedProvider && PROVIDER_MODEL_HINTS[watchedProvider]
                    ? "选择模型或输入自定义标识"
                    : "如 gpt-4o、deepseek-chat"
              }
              maxLength={100}
              allowClear
              options={
                watchedProvider && PROVIDER_MODEL_HINTS[watchedProvider]
                  ? PROVIDER_MODEL_HINTS[watchedProvider]
                      .split(" / ")
                      .filter(Boolean)
                      .map((m) => ({ value: m.trim(), label: m.trim() }))
                  : []
              }
              filterOption={(inputValue, option) =>
                (option?.value ?? "").toLowerCase().includes(inputValue.toLowerCase())
              }
            />
          </Form.Item>
          {watchedProvider === "doubao" && (
            <div
              style={{
                marginTop: -16,
                marginBottom: 16,
                padding: "10px 14px",
                background: "#fffbe6",
                border: "1px solid #ffe58f",
                borderRadius: 6,
                fontSize: 13,
                lineHeight: 1.8,
              }}
            >
              <strong>💡 火山方舟（豆包）接入必读：</strong>
              <br />
              1. 建议使用 <strong>Endpoint ID</strong>（推理接入点），比直接使用模型 ID 更稳定
              <br />
              2. 登录{" "}
              <a href="https://console.volcengine.com/ark/region:ark+cn-beijing/endpoint" target="_blank" rel="noreferrer">
                火山方舟控制台
              </a>{" "}
              → 创建推理接入点 → 复制 Endpoint ID（如 <code>ep-20250101123456-xxxxx</code>）
              <br />
              3. 或从控制台的「模型列表」中复制已开通的 Model ID
              <br />
              4. 将复制的 ID 粘贴到上方输入框中
            </div>
          )}
          <Form.Item
            name="api_key"
            label="API 密钥"
            tooltip={editingModel?.has_api_key ? "已配置密钥（输入新值覆盖，留空不修改）" : "输入你的 API 密钥（如 sk-xxx），将加密存储"}
            rules={[{ max: 500, message: "不能超过 500 字符" }]}
          >
            <Input.Password
              placeholder={editingModel?.has_api_key ? "已配置（输入新密钥覆盖）" : "输入 API 密钥（sk-xxx...）"}
              maxLength={500}
            />
          </Form.Item>
          <Form.Item name="api_base" label="API 基础地址（可选）" tooltip="自定义 API 端点地址，留空则使用供应商默认地址"
            rules={[{ max: 500, message: "不能超过 500 字符" }]}>
            <Input placeholder="如 https://api.openai.com/v1（留空使用默认）" maxLength={500} />
          </Form.Item>
          <Form.Item name="description" label="配置描述（可选）" rules={[{ max: 500, message: "不能超过 500 字符" }]}>
            <Input.TextArea rows={2} placeholder="备注说明" maxLength={500} showCount />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
