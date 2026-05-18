/**
 * RoleList.tsx - 角色管理页面
 * 支持角色列表展示、创建、编辑、删除、权限分配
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
  Popconfirm,
  Typography,
  message,
  Card,
  Row,
  Col,
  Select,
  Transfer,
} from "antd";
import {
  PlusOutlined,
  SearchOutlined,
  EditOutlined,
  DeleteOutlined,
  SafetyCertificateOutlined,
  ReloadOutlined,
} from "@ant-design/icons";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import type { ColumnsType } from "antd/es/table";
import api from "../../services/api";

const { Title } = Typography;

/** 权限数据类型 */
interface PermissionItem {
  id: string;
  name: string;
  code: string;
  resource: string;
  action: string;
  description: string | null;
}

/** 角色数据类型 */
interface RoleItem {
  id: string;
  name: string;
  code: string;
  description: string | null;
  is_system: boolean;
  permissions: PermissionItem[];
  created_at: string;
  updated_at: string;
}

export default function RoleListPage() {
  const queryClient = useQueryClient();
  const [searchKeyword, setSearchKeyword] = useState("");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingRole, setEditingRole] = useState<RoleItem | null>(null);
  const [permModalOpen, setPermModalOpen] = useState(false);
  const [permRoleId, setPermRoleId] = useState<string | null>(null);
  const [selectedPermIds, setSelectedPermIds] = useState<string[]>([]);
  const [form] = Form.useForm();

  // 查询角色列表
  const { data, isLoading } = useQuery({
    queryKey: ["roles", page, pageSize, searchKeyword],
    queryFn: async () => {
      const { data } = await api.get("/roles", {
        params: { page, page_size: pageSize, keyword: searchKeyword || undefined },
      });
      return data;
    },
  });

  // 查询所有权限
  const { data: allPermissions } = useQuery({
    queryKey: ["permissions-all"],
    queryFn: async () => {
      const { data } = await api.get("/permissions/all");
      return data as PermissionItem[];
    },
  });

  // 创建/更新角色 mutation
  const saveMutation = useMutation({
    mutationFn: async (values: Record<string, unknown>) => {
      if (editingRole) {
        return api.put(`/roles/${editingRole.id}`, values);
      }
      return api.post("/roles", values);
    },
    onSuccess: () => {
      message.success(editingRole ? "角色更新成功" : "角色创建成功");
      setModalOpen(false);
      setEditingRole(null);
      form.resetFields();
      queryClient.invalidateQueries({ queryKey: ["roles"] });
      queryClient.invalidateQueries({ queryKey: ["roles-all"] });
      queryClient.invalidateQueries({ queryKey: ["users"] });
    },
    onError: (error: unknown) => {
      const err = error as { response?: { data?: { detail?: string } } };
      message.error(err?.response?.data?.detail || "操作失败");
    },
  });

  // 删除角色 mutation
  const deleteMutation = useMutation({
    mutationFn: (roleId: string) => api.delete(`/roles/${roleId}`),
    onSuccess: () => {
      message.success("角色已删除");
      queryClient.invalidateQueries({ queryKey: ["roles"] });
      queryClient.invalidateQueries({ queryKey: ["roles-all"] });
      queryClient.invalidateQueries({ queryKey: ["users"] });
    },
    onError: (error: unknown) => {
      const err = error as { response?: { data?: { detail?: string } } };
      message.error(err?.response?.data?.detail || "删除失败");
    },
  });

  // 分配权限 mutation
  const assignPermMutation = useMutation({
    mutationFn: ({ roleId, permIds }: { roleId: string; permIds: string[] }) =>
      api.put(`/roles/${roleId}/permissions`, { permission_ids: permIds }),
    onSuccess: () => {
      message.success("权限分配成功");
      setPermModalOpen(false);
      setPermRoleId(null);
      queryClient.invalidateQueries({ queryKey: ["roles"] });
      queryClient.invalidateQueries({ queryKey: ["roles-all"] });
      queryClient.invalidateQueries({ queryKey: ["users"] });
    },
    onError: (error: unknown) => {
      const err = error as { response?: { data?: { detail?: string } } };
      message.error(err?.response?.data?.detail || "权限分配失败");
    },
  });

  // 打开创建/编辑弹窗
  const openModal = (role?: RoleItem) => {
    setEditingRole(role || null);
    if (role) {
      form.setFieldsValue({
        name: role.name,
        code: role.code,
        description: role.description,
        permission_ids: role.permissions.map((p) => p.id),
      });
    } else {
      form.resetFields();
    }
    setModalOpen(true);
  };

  // 打开权限分配弹窗
  const openPermModal = (role: RoleItem) => {
    setPermRoleId(role.id);
    setSelectedPermIds(role.permissions.map((p) => p.id));
    setPermModalOpen(true);
  };

  // 表格列定义
  const columns: ColumnsType<RoleItem> = [
    {
      title: "角色名称",
      dataIndex: "name",
      key: "name",
      width: 150,
    },
    {
      title: "角色编码",
      dataIndex: "code",
      key: "code",
      width: 150,
    },
    {
      title: "描述",
      dataIndex: "description",
      key: "description",
      width: 200,
      render: (v: string | null) => v || "-",
    },
    {
      title: "权限",
      dataIndex: "permissions",
      key: "permissions",
      width: 300,
      render: (permissions: PermissionItem[]) => (
        <Space size={4} wrap>
          {permissions.length > 0
            ? permissions.map((p) => (
                <Tag key={p.id} color="green">
                  {p.name}
                </Tag>
              ))
            : <Tag>无权限</Tag>}
        </Space>
      ),
    },
    {
      title: "系统内置",
      dataIndex: "is_system",
      key: "is_system",
      width: 90,
      render: (v: boolean) => (v ? <Tag color="orange">内置</Tag> : <Tag>自定义</Tag>),
    },
    {
      title: "操作",
      key: "actions",
      width: 260,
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
            icon={<SafetyCertificateOutlined />}
            onClick={() => openPermModal(record)}
          >
            分配权限
          </Button>
          {!record.is_system && (
            <Popconfirm
              title="确定删除该角色？"
              onConfirm={() => deleteMutation.mutate(record.id)}
            >
              <Button type="link" size="small" danger icon={<DeleteOutlined />}>
                删除
              </Button>
            </Popconfirm>
          )}
        </Space>
      ),
    },
  ];

  return (
    <div>
      <Title level={4} style={{ marginBottom: 24 }}>
        角色管理
      </Title>

      {/* 搜索和操作栏 */}
      <Card style={{ marginBottom: 16 }}>
        <Row justify="space-between" align="middle">
          <Col>
            <Space>
              <Input
                placeholder="搜索角色名称或编码"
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
                onClick={() => queryClient.invalidateQueries({ queryKey: ["roles"] })}
              >
                刷新
              </Button>
            </Space>
          </Col>
          <Col>
            <Button type="primary" icon={<PlusOutlined />} onClick={() => openModal()}>
              创建角色
            </Button>
          </Col>
        </Row>
      </Card>

      {/* 角色表格 */}
      <Card>
        <Table<RoleItem>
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

      {/* 创建/编辑角色弹窗 */}
      <Modal
        title={editingRole ? "编辑角色" : "创建角色"}
        open={modalOpen}
        onCancel={() => {
          setModalOpen(false);
          setEditingRole(null);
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
          initialValues={{ permission_ids: [] }}
        >
          <Form.Item
            name="name"
            label="角色名称"
            rules={[
              { required: true, message: "请输入角色名称" },
              { min: 2, message: "角色名称至少 2 个字符" },
              { max: 50, message: "角色名称不能超过 50 个字符" },
              { pattern: /^[\u4e00-\u9fa5a-zA-Z0-9_]+$/, message: "只允许中英文、数字和下划线" },
            ]}
          >
            <Input placeholder="请输入角色名称" maxLength={50} showCount />
          </Form.Item>

          <Form.Item
            name="code"
            label="角色编码"
            rules={[
              { required: true, message: "请输入角色编码" },
              { min: 2, message: "角色编码至少 2 个字符" },
              { max: 50, message: "角色编码不能超过 50 个字符" },
              { pattern: /^[a-z][a-z0-9_]*$/, message: "编码必须以小写字母开头，只允许小写字母、数字和下划线" },
            ]}
          >
            <Input placeholder="请输入角色编码（如 admin、tester）" maxLength={50} showCount />
          </Form.Item>

          <Form.Item
            name="description"
            label="描述"
            rules={[
              { max: 200, message: "描述不能超过 200 个字符" },
            ]}
          >
            <Input.TextArea rows={3} placeholder="请输入角色描述" maxLength={200} showCount />
          </Form.Item>

          <Form.Item name="permission_ids" label="关联权限">
            <Select
              mode="multiple"
              placeholder="选择权限"
              options={allPermissions?.map((p) => ({
                label: `${p.name} (${p.code})`,
                value: p.id,
              }))}
            />
          </Form.Item>
        </Form>
      </Modal>

      {/* 权限分配弹窗（穿梭框） */}
      <Modal
        title="分配权限"
        open={permModalOpen}
        onCancel={() => {
          setPermModalOpen(false);
          setPermRoleId(null);
        }}
        onOk={() => {
          if (permRoleId) {
            assignPermMutation.mutate({ roleId: permRoleId, permIds: selectedPermIds });
          }
        }}
        confirmLoading={assignPermMutation.isPending}
        width={700}
      >
        <Transfer
          dataSource={(allPermissions || []).map((p) => ({
            key: p.id,
            title: p.name,
            description: p.code,
          }))}
          targetKeys={selectedPermIds}
          onChange={(targetKeys) => setSelectedPermIds(targetKeys as string[])}
          render={(item) => item.title || ""}
          listStyle={{ width: 280, height: 400 }}
          titles={["可选权限", "已分配权限"]}
          showSearch
        />
      </Modal>
    </div>
  );
}