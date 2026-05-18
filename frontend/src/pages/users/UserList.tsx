/**
 * UserList.tsx - 用户管理页面
 * 支持用户列表展示、创建、编辑、删除、重置密码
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
  Switch,
  Popconfirm,
  Typography,
  message,
  Card,
  Row,
  Col,
} from "antd";
import {
  PlusOutlined,
  SearchOutlined,
  EditOutlined,
  DeleteOutlined,
  KeyOutlined,
  ReloadOutlined,
} from "@ant-design/icons";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import type { ColumnsType } from "antd/es/table";
import api from "../../services/api";

const { Title } = Typography;

/** 用户数据类型 */
interface UserItem {
  id: string;
  username: string;
  email: string;
  is_active: boolean;
  is_superuser: boolean;
  roles: { id: string; name: string; code: string }[];
  created_at: string;
  updated_at: string;
}

/** 角色选项类型 */
interface RoleOption {
  id: string;
  name: string;
  code: string;
}

export default function UserListPage() {
  const queryClient = useQueryClient();
  const [searchKeyword, setSearchKeyword] = useState("");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingUser, setEditingUser] = useState<UserItem | null>(null);
  const [passwordModalOpen, setPasswordModalOpen] = useState(false);
  const [resetUserId, setResetUserId] = useState<string | null>(null);
  const [form] = Form.useForm();
  const [passwordForm] = Form.useForm();

  // 查询用户列表
  const { data, isLoading } = useQuery({
    queryKey: ["users", page, pageSize, searchKeyword],
    queryFn: async () => {
      const { data } = await api.get("/users", {
        params: { page, page_size: pageSize, keyword: searchKeyword || undefined },
      });
      return data;
    },
  });

  // 查询所有角色（用于分配）
  const { data: rolesData } = useQuery({
    queryKey: ["roles-all"],
    queryFn: async () => {
      const { data } = await api.get("/roles/all");
      return data as RoleOption[];
    },
  });

  // 创建/更新用户 mutation
  const saveMutation = useMutation({
    mutationFn: async (values: Record<string, unknown>) => {
      if (editingUser) {
        return api.put(`/users/${editingUser.id}`, values);
      }
      return api.post("/users", values);
    },
    onSuccess: () => {
      message.success(editingUser ? "用户更新成功" : "用户创建成功");
      setModalOpen(false);
      setEditingUser(null);
      form.resetFields();
      queryClient.invalidateQueries({ queryKey: ["users"] });
      queryClient.invalidateQueries({ queryKey: ["users-all"] });
      queryClient.invalidateQueries({ queryKey: ["apikeys"] });
    },
    onError: (error: unknown) => {
      const err = error as { response?: { data?: { detail?: string } } };
      message.error(err?.response?.data?.detail || "操作失败");
    },
  });

  // 删除用户 mutation
  const deleteMutation = useMutation({
    mutationFn: (userId: string) => api.delete(`/users/${userId}`),
    onSuccess: () => {
      message.success("用户已删除");
      queryClient.invalidateQueries({ queryKey: ["users"] });
      queryClient.invalidateQueries({ queryKey: ["users-all"] });
      queryClient.invalidateQueries({ queryKey: ["apikeys"] });
    },
    onError: (error: unknown) => {
      const err = error as { response?: { data?: { detail?: string } } };
      message.error(err?.response?.data?.detail || "删除失败");
    },
  });

  // 重置密码 mutation
  const resetPasswordMutation = useMutation({
    mutationFn: ({ userId, newPassword }: { userId: string; newPassword: string }) =>
      api.put(`/users/${userId}/reset-password`, { new_password: newPassword }),
    onSuccess: () => {
      message.success("密码重置成功");
      setPasswordModalOpen(false);
      setResetUserId(null);
      passwordForm.resetFields();
    },
    onError: (error: unknown) => {
      const err = error as { response?: { data?: { detail?: string } } };
      message.error(err?.response?.data?.detail || "密码重置失败");
    },
  });

  // 打开创建/编辑弹窗
  const openModal = (user?: UserItem) => {
    setEditingUser(user || null);
    if (user) {
      form.setFieldsValue({
        username: user.username,
        email: user.email,
        is_active: user.is_active,
        is_superuser: user.is_superuser,
        role_ids: user.roles.map((r) => r.id),
      });
    } else {
      form.resetFields();
    }
    setModalOpen(true);
  };

  // 打开重置密码弹窗
  const openPasswordModal = (userId: string) => {
    setResetUserId(userId);
    passwordForm.resetFields();
    setPasswordModalOpen(true);
  };

  // 表格列定义
  const columns: ColumnsType<UserItem> = [
    {
      title: "用户名",
      dataIndex: "username",
      key: "username",
      width: 150,
    },
    {
      title: "邮箱",
      dataIndex: "email",
      key: "email",
      width: 220,
    },
    {
      title: "角色",
      dataIndex: "roles",
      key: "roles",
      width: 200,
      render: (roles: RoleOption[]) => (
        <Space size={4} wrap>
          {roles.length > 0
            ? roles.map((r) => (
                <Tag key={r.id} color="blue">
                  {r.name}
                </Tag>
              ))
            : <Tag>无角色</Tag>}
        </Space>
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
      title: "超级管理员",
      dataIndex: "is_superuser",
      key: "is_superuser",
      width: 100,
      render: (v: boolean) => (v ? <Tag color="gold">是</Tag> : <Tag>否</Tag>),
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
      width: 240,
      fixed: "right",
      render: (_, record) => (
        <Space>
          <Button
            type="link"
            size="small"
            icon={<EditOutlined />}
            onClick={() => openModal(record)}
          >
            编辑
          </Button>
          <Button
            type="link"
            size="small"
            icon={<KeyOutlined />}
            onClick={() => openPasswordModal(record.id)}
          >
            重置密码
          </Button>
          <Popconfirm
            title="确定删除该用户？"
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
        用户管理
      </Title>

      {/* 搜索和操作栏 */}
      <Card style={{ marginBottom: 16 }}>
        <Row justify="space-between" align="middle">
          <Col>
            <Space>
              <Input
                placeholder="搜索用户名或邮箱"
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
                onClick={() => queryClient.invalidateQueries({ queryKey: ["users"] })}
              >
                刷新
              </Button>
            </Space>
          </Col>
          <Col>
            <Button type="primary" icon={<PlusOutlined />} onClick={() => openModal()}>
              创建用户
            </Button>
          </Col>
        </Row>
      </Card>

      {/* 用户表格 */}
      <Card>
        <Table<UserItem>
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

      {/* 创建/编辑用户弹窗 */}
      <Modal
        title={editingUser ? "编辑用户" : "创建用户"}
        open={modalOpen}
        onCancel={() => {
          setModalOpen(false);
          setEditingUser(null);
          form.resetFields();
        }}
        onOk={() => form.submit()}
        confirmLoading={saveMutation.isPending}
        width={560}
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={(values) => saveMutation.mutate(values)}
          initialValues={{ is_active: true, is_superuser: false, role_ids: [] }}
        >
          <Form.Item
            name="username"
            label="用户名"
            rules={[
              { required: true, message: "请输入用户名" },
              { min: 3, message: "用户名至少 3 个字符" },
              { max: 50, message: "用户名不能超过 50 个字符" },
              { pattern: /^[a-zA-Z][a-zA-Z0-9_]*$/, message: "用户名必须以字母开头，只允许字母、数字和下划线" },
            ]}
          >
            <Input placeholder="请输入用户名" maxLength={50} showCount />
          </Form.Item>

          <Form.Item
            name="email"
            label="邮箱"
            rules={[
              { required: true, message: "请输入邮箱" },
              { type: "email", message: "请输入有效的邮箱地址" },
              { max: 255, message: "邮箱不能超过 255 个字符" },
            ]}
          >
            <Input placeholder="请输入邮箱" maxLength={255} />
          </Form.Item>

          {!editingUser && (
            <Form.Item
              name="password"
              label="密码"
              rules={[
                { required: true, message: "请输入密码" },
                { min: 6, message: "密码至少 6 个字符" },
                { max: 128, message: "密码不能超过 128 个字符" },
              ]}
            >
              <Input.Password placeholder="请输入密码" maxLength={128} showCount />
            </Form.Item>
          )}

          <Form.Item name="role_ids" label="角色">
            <Select
              mode="multiple"
              placeholder="选择角色"
              options={rolesData?.map((r) => ({
                label: r.name,
                value: r.id,
              }))}
            />
          </Form.Item>

          <Row gutter={16}>
            <Col span={12}>
              <Form.Item name="is_active" label="启用状态" valuePropName="checked">
                <Switch checkedChildren="启用" unCheckedChildren="禁用" />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item name="is_superuser" label="超级管理员" valuePropName="checked">
                <Switch checkedChildren="是" unCheckedChildren="否" />
              </Form.Item>
            </Col>
          </Row>
        </Form>
      </Modal>

      {/* 重置密码弹窗 */}
      <Modal
        title="重置密码"
        open={passwordModalOpen}
        onCancel={() => {
          setPasswordModalOpen(false);
          setResetUserId(null);
          passwordForm.resetFields();
        }}
        onOk={() => passwordForm.submit()}
        confirmLoading={resetPasswordMutation.isPending}
      >
        <Form
          form={passwordForm}
          layout="vertical"
          onFinish={(values) =>
            resetPasswordMutation.mutate({
              userId: resetUserId!,
              newPassword: values.new_password,
            })
          }
        >
          <Form.Item
            name="new_password"
            label="新密码"
            rules={[
              { required: true, message: "请输入新密码" },
              { min: 6, message: "密码至少 6 个字符" },
              { max: 128, message: "密码不能超过 128 个字符" },
            ]}
          >
            <Input.Password placeholder="请输入新密码" maxLength={128} showCount />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}