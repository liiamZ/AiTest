/**
 * ApiKeyList.tsx - API KEY 管理页面
 * 支持 KEY 生成、列表展示、启用/禁用、删除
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
  Popconfirm,
  Typography,
  message,
  Card,
  Row,
  Col,
  Alert,
} from "antd";
import {
  PlusOutlined,
  SearchOutlined,
  DeleteOutlined,
  ReloadOutlined,
  KeyOutlined,
  CopyOutlined,
  StopOutlined,
  CheckCircleOutlined,
} from "@ant-design/icons";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import type { ColumnsType } from "antd/es/table";
import api from "../../services/api";

const { Title, Text } = Typography;

/** API Key 数据类型 */
interface ApiKeyItem {
  id: string;
  name: string;
  key_prefix: string;
  is_active: boolean;
  expires_at: string | null;
  last_used_at: string | null;
  created_at: string;
}

/** 用户选项类型 */
interface UserOption {
  id: string;
  username: string;
}

export default function ApiKeyListPage() {
  const queryClient = useQueryClient();
  const [searchKeyword, setSearchKeyword] = useState("");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [modalOpen, setModalOpen] = useState(false);
  const [generatedKey, setGeneratedKey] = useState<string | null>(null);
  const [form] = Form.useForm();

  // 查询 KEY 列表
  const { data, isLoading } = useQuery({
    queryKey: ["apikeys", page, pageSize, searchKeyword],
    queryFn: async () => {
      const { data } = await api.get("/api-keys", {
        params: { page, page_size: pageSize, keyword: searchKeyword || undefined },
      });
      return data;
    },
  });

  // 查询用户列表（用于 KEY 绑定）
  const { data: usersData } = useQuery({
    queryKey: ["users-all"],
    queryFn: async () => {
      const { data } = await api.get("/users/all");
      return data as UserOption[];
    },
  });

  // 生成 KEY mutation
  const generateMutation = useMutation({
    mutationFn: (values: { name: string; user_id?: string; expires_in_days?: number }) =>
      api.post("/api-keys", values),
    onSuccess: (response) => {
      setGeneratedKey(response.data.api_key);
      message.success("KEY 生成成功");
      form.resetFields();
      queryClient.invalidateQueries({ queryKey: ["apikeys"] });
    },
    onError: (error: unknown) => {
      const err = error as { response?: { data?: { detail?: string } } };
      message.error(err?.response?.data?.detail || "生成失败");
    },
  });

  // 启用/禁用 KEY mutation
  const toggleMutation = useMutation({
    mutationFn: ({ keyId, active }: { keyId: string; active: boolean }) =>
      api.put(`/api-keys/${keyId}/toggle`, { is_active: active }),
    onSuccess: () => {
      message.success("状态更新成功");
      queryClient.invalidateQueries({ queryKey: ["apikeys"] });
    },
    onError: (error: unknown) => {
      const err = error as { response?: { data?: { detail?: string } } };
      message.error(err?.response?.data?.detail || "操作失败");
    },
  });

  // 删除 KEY mutation
  const deleteMutation = useMutation({
    mutationFn: (keyId: string) => api.delete(`/api-keys/${keyId}`),
    onSuccess: () => {
      message.success("KEY 已删除");
      queryClient.invalidateQueries({ queryKey: ["apikeys"] });
    },
    onError: (error: unknown) => {
      const err = error as { response?: { data?: { detail?: string } } };
      message.error(err?.response?.data?.detail || "删除失败");
    },
  });

  // 复制到剪贴板
  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text).then(() => {
      message.success("已复制到剪贴板");
    });
  };

  // 表格列定义
  const columns: ColumnsType<ApiKeyItem> = [
    {
      title: "名称",
      dataIndex: "name",
      key: "name",
      width: 180,
    },
    {
      title: "KEY 前缀",
      dataIndex: "key_prefix",
      key: "key_prefix",
      width: 200,
      render: (prefix: string) => (
        <Text code copyable>
          {prefix}****
        </Text>
      ),
    },
    {
      title: "状态",
      dataIndex: "is_active",
      key: "is_active",
      width: 80,
      render: (active: boolean) =>
        active ? <Tag color="green">启用</Tag> : <Tag color="red">禁用</Tag>,
    },
    {
      title: "过期时间",
      dataIndex: "expires_at",
      key: "expires_at",
      width: 180,
      render: (v: string | null) =>
        v ? new Date(v).toLocaleString("zh-CN") : <Tag>永不过期</Tag>,
    },
    {
      title: "最后使用",
      dataIndex: "last_used_at",
      key: "last_used_at",
      width: 180,
      render: (v: string | null) =>
        v ? new Date(v).toLocaleString("zh-CN") : <Tag>从未使用</Tag>,
    },
    {
      title: "创建时间",
      dataIndex: "created_at",
      key: "created_at",
      width: 180,
      render: (v: string) => new Date(v).toLocaleString("zh-CN"),
    },
    {
      title: "操作",
      key: "actions",
      width: 200,
      fixed: "right",
      render: (_, record) => (
        <Space>
          {record.is_active ? (
            <Popconfirm
              title="确定禁用该 KEY？"
              onConfirm={() =>
                toggleMutation.mutate({ keyId: record.id, active: false })
              }
            >
              <Button
                type="link"
                size="small"
                icon={<StopOutlined />}
                danger
              >
                禁用
              </Button>
            </Popconfirm>
          ) : (
            <Popconfirm
              title="确定启用该 KEY？"
              onConfirm={() =>
                toggleMutation.mutate({ keyId: record.id, active: true })
              }
            >
              <Button
                type="link"
                size="small"
                icon={<CheckCircleOutlined />}
              >
                启用
              </Button>
            </Popconfirm>
          )}
          <Popconfirm
            title="确定删除该 KEY？删除后不可恢复"
            onConfirm={() => deleteMutation.mutate(record.id)}
          >
            <Button type="link" size="small" danger icon={<DeleteOutlined />}>
              删除
            </Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <Title level={4} style={{ marginBottom: 24 }}>
        API KEY 管理
      </Title>

      {/* 搜索和操作栏 */}
      <Card style={{ marginBottom: 16 }}>
        <Row justify="space-between" align="middle">
          <Col>
            <Space>
              <Input
                placeholder="搜索 KEY 名称"
                prefix={<SearchOutlined />}
                value={searchKeyword}
                onChange={(e) => {
                  setSearchKeyword(e.target.value);
                  setPage(1);
                }}
                style={{ width: 260 }}
                allowClear
              />
              <Button
                icon={<ReloadOutlined />}
                onClick={() => queryClient.invalidateQueries({ queryKey: ["apikeys"] })}
              >
                刷新
              </Button>
            </Space>
          </Col>
          <Col>
            <Button
              type="primary"
              icon={<PlusOutlined />}
              onClick={() => {
                setGeneratedKey(null);
                setModalOpen(true);
              }}
            >
              生成 KEY
            </Button>
          </Col>
        </Row>
      </Card>

      {/* KEY 表格 */}
      <Card>
        <Table<ApiKeyItem>
          columns={columns}
          dataSource={data?.items || []}
          rowKey="id"
          loading={isLoading}
          scroll={{ x: 1100 }}
          pagination={{
            current: page,
            pageSize: pageSize,
            total: data?.total || 0,
            showSizeChanger: true,
            showTotal: (total) => `共 ${total} 条`,
            onChange: (p, ps) => {
              setPage(p);
              setPageSize(ps);
            },
          }}
        />
      </Card>

      {/* 生成 KEY 弹窗 */}
      <Modal
        title="生成 API KEY"
        open={modalOpen}
        onCancel={() => {
          setModalOpen(false);
          setGeneratedKey(null);
          form.resetFields();
        }}
        footer={
          generatedKey
            ? [
                <Button
                  key="close"
                  onClick={() => {
                    setModalOpen(false);
                    setGeneratedKey(null);
                    form.resetFields();
                  }}
                >
                  关闭
                </Button>,
              ]
            : [
                <Button
                  key="cancel"
                  onClick={() => {
                    setModalOpen(false);
                    setGeneratedKey(null);
                    form.resetFields();
                  }}
                >
                  取消
                </Button>,
                <Button
                  key="submit"
                  type="primary"
                  loading={generateMutation.isPending}
                  onClick={() => form.submit()}
                >
                  生成
                </Button>,
              ]
        }
        width={560}
      >
        {generatedKey ? (
          <div>
            <Alert
              type="success"
              message="KEY 生成成功"
              description="请立即复制并妥善保管此 KEY，关闭后将无法再次查看完整 KEY。"
              style={{ marginBottom: 16 }}
            />
            <Input
              value={generatedKey}
              readOnly
              addonAfter={
                <Button
                  type="link"
                  size="small"
                  icon={<CopyOutlined />}
                  onClick={() => copyToClipboard(generatedKey)}
                >
                  复制
                </Button>
              }
              style={{ fontFamily: "monospace" }}
            />
          </div>
        ) : (
          <Form
            form={form}
            layout="vertical"
            onFinish={(values) => generateMutation.mutate(values)}
          >
            <Form.Item
              name="name"
              label="KEY 名称"
              rules={[
                { required: true, message: "请输入 KEY 名称" },
                { min: 1, message: "KEY 名称至少 1 个字符" },
                { max: 100, message: "KEY 名称不能超过 100 个字符" },
              ]}
            >
              <Input placeholder="请输入 KEY 名称（如：自动化测试 KEY）" maxLength={100} showCount />
            </Form.Item>

            <Form.Item name="user_id" label="绑定用户（可选）">
              <Select
                placeholder="选择用户"
                allowClear
                showSearch
                filterOption={(input, option) =>
                  (option?.label as string)?.toLowerCase().includes(input.toLowerCase())
                }
                options={usersData?.map((u) => ({
                  label: u.username,
                  value: u.id,
                }))}
              />
            </Form.Item>

            <Form.Item
              name="expires_in_days"
              label="过期天数（可选）"
              rules={[
                { type: "number", min: 1, message: "过期天数必须大于 0" },
              ]}
            >
              <Select
                placeholder="选择过期时间（留空永不过期）"
                allowClear
                options={[
                  { label: "30 天", value: 30 },
                  { label: "90 天", value: 90 },
                  { label: "180 天", value: 180 },
                  { label: "365 天", value: 365 },
                ]}
              />
            </Form.Item>
          </Form>
        )}
      </Modal>
    </div>
  );
}