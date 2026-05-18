/**
 * OrganizationList.tsx - 组织管理页面
 * 支持组织树形展示、创建、编辑、删除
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
  InputNumber,
  Popconfirm,
  Typography,
  message,
  Card,
  Row,
  Col,
  TreeSelect,
  Tree,
} from "antd";
import {
  PlusOutlined,
  SearchOutlined,
  EditOutlined,
  DeleteOutlined,
  ReloadOutlined,
  ApartmentOutlined,
} from "@ant-design/icons";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import type { ColumnsType } from "antd/es/table";
import api from "../../services/api";

const { Title } = Typography;

/** 组织数据类型 */
interface OrgItem {
  id: string;
  name: string;
  code: string;
  parent_id: string | null;
  description: string | null;
  sort_order: number;
  children?: OrgItem[];
  created_at: string;
  updated_at: string;
}

/** 树节点类型 */
interface TreeNode {
  title: string;
  value: string;
  key: string;
  children?: TreeNode[];
}

export default function OrganizationListPage() {
  const queryClient = useQueryClient();
  const [searchKeyword, setSearchKeyword] = useState("");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingOrg, setEditingOrg] = useState<OrgItem | null>(null);
  const [viewMode, setViewMode] = useState<"table" | "tree">("table");
  const [form] = Form.useForm();

  // 查询组织列表（分页）
  const { data, isLoading } = useQuery({
    queryKey: ["organizations", page, pageSize, searchKeyword],
    queryFn: async () => {
      const { data } = await api.get("/organizations", {
        params: { page, page_size: pageSize, keyword: searchKeyword || undefined },
      });
      return data;
    },
  });

  // 查询组织树
  const { data: orgTree } = useQuery({
    queryKey: ["organizations-tree"],
    queryFn: async () => {
      const { data } = await api.get("/organizations/tree");
      return data as OrgItem[];
    },
  });

  // 查询所有组织（用于父组织选择）
  const { data: allOrgs } = useQuery({
    queryKey: ["organizations-all"],
    queryFn: async () => {
      const { data } = await api.get("/organizations/all");
      return data as OrgItem[];
    },
  });

  // 创建/更新组织 mutation
  const saveMutation = useMutation({
    mutationFn: async (values: Record<string, unknown>) => {
      if (editingOrg) {
        return api.put(`/organizations/${editingOrg.id}`, values);
      }
      return api.post("/organizations", values);
    },
    onSuccess: () => {
      message.success(editingOrg ? "组织更新成功" : "组织创建成功");
      setModalOpen(false);
      setEditingOrg(null);
      form.resetFields();
      queryClient.invalidateQueries({ queryKey: ["organizations"] });
      queryClient.invalidateQueries({ queryKey: ["organizations-tree"] });
      queryClient.invalidateQueries({ queryKey: ["organizations-all"] });
    },
    onError: (error: unknown) => {
      const err = error as { response?: { data?: { detail?: string } } };
      message.error(err?.response?.data?.detail || "操作失败");
    },
  });

  // 删除组织 mutation
  const deleteMutation = useMutation({
    mutationFn: (orgId: string) => api.delete(`/organizations/${orgId}`),
    onSuccess: () => {
      message.success("组织已删除（含子组织）");
      queryClient.invalidateQueries({ queryKey: ["organizations"] });
      queryClient.invalidateQueries({ queryKey: ["organizations-tree"] });
      queryClient.invalidateQueries({ queryKey: ["organizations-all"] });
    },
    onError: (error: unknown) => {
      const err = error as { response?: { data?: { detail?: string } } };
      message.error(err?.response?.data?.detail || "删除失败");
    },
  });

  // 打开创建/编辑弹窗
  const openModal = (org?: OrgItem) => {
    setEditingOrg(org || null);
    if (org) {
      form.setFieldsValue({
        name: org.name,
        code: org.code,
        parent_id: org.parent_id,
        description: org.description,
        sort_order: org.sort_order,
      });
    } else {
      form.resetFields();
    }
    setModalOpen(true);
  };

  // 将组织树转换为 TreeSelect 数据
  const convertToTreeData = (orgs: OrgItem[]): TreeNode[] => {
    return orgs.map((org) => ({
      title: org.name,
      value: org.id,
      key: org.id,
      children: org.children ? convertToTreeData(org.children) : undefined,
    }));
  };

  // 表格列定义
  const columns: ColumnsType<OrgItem> = [
    {
      title: "组织名称",
      dataIndex: "name",
      key: "name",
      width: 200,
    },
    {
      title: "组织编码",
      dataIndex: "code",
      key: "code",
      width: 150,
    },
    {
      title: "父组织",
      dataIndex: "parent_id",
      key: "parent_id",
      width: 150,
      render: (parentId: string | null) => {
        if (!parentId) return <Tag>根组织</Tag>;
        const parent = allOrgs?.find((o) => o.id === parentId);
        return parent?.name || "-";
      },
    },
    {
      title: "描述",
      dataIndex: "description",
      key: "description",
      width: 200,
      render: (v: string | null) => v || "-",
    },
    {
      title: "排序",
      dataIndex: "sort_order",
      key: "sort_order",
      width: 80,
    },
    {
      title: "操作",
      key: "actions",
      width: 180,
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
          <Popconfirm
            title="确定删除该组织？将同时删除所有子组织"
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
        组织管理
      </Title>

      {/* 搜索和操作栏 */}
      <Card style={{ marginBottom: 16 }}>
        <Row justify="space-between" align="middle">
          <Col>
            <Space>
              <Input
                placeholder="搜索组织名称或编码"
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
                onClick={() => {
                  queryClient.invalidateQueries({ queryKey: ["organizations"] });
                  queryClient.invalidateQueries({ queryKey: ["organizations-tree"] });
                }}
              >
                刷新
              </Button>
              <Button
                icon={<ApartmentOutlined />}
                onClick={() => setViewMode(viewMode === "table" ? "tree" : "table")}
              >
                {viewMode === "table" ? "树形视图" : "列表视图"}
              </Button>
            </Space>
          </Col>
          <Col>
            <Button type="primary" icon={<PlusOutlined />} onClick={() => openModal()}>
              创建组织
            </Button>
          </Col>
        </Row>
      </Card>

      {/* 组织展示 */}
      <Card>
        {viewMode === "table" ? (
          <Table<OrgItem>
            columns={columns}
            dataSource={data?.items || []}
            rowKey="id"
            loading={isLoading}
            scroll={{ x: 900 }}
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
        ) : (
          <Tree
            treeData={convertToTreeData(orgTree || [])}
            defaultExpandAll
            blockNode
            titleRender={(node) => (
              <Space>
                <ApartmentOutlined />
                <span>{node.title as string}</span>
              </Space>
            )}
          />
        )}
      </Card>

      {/* 创建/编辑组织弹窗 */}
      <Modal
        title={editingOrg ? "编辑组织" : "创建组织"}
        open={modalOpen}
        onCancel={() => {
          setModalOpen(false);
          setEditingOrg(null);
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
          initialValues={{ sort_order: 0 }}
        >
          <Form.Item
            name="name"
            label="组织名称"
            rules={[
              { required: true, message: "请输入组织名称" },
              { min: 2, message: "组织名称至少 2 个字符" },
              { max: 100, message: "组织名称不能超过 100 个字符" },
            ]}
          >
            <Input placeholder="请输入组织名称" maxLength={100} showCount />
          </Form.Item>

          <Form.Item
            name="code"
            label="组织编码"
            rules={[
              { required: true, message: "请输入组织编码" },
              { min: 2, message: "组织编码至少 2 个字符" },
              { max: 50, message: "组织编码不能超过 50 个字符" },
              { pattern: /^[a-z][a-z0-9_]*$/, message: "编码必须以小写字母开头，只允许小写字母、数字和下划线" },
            ]}
          >
            <Input placeholder="请输入组织编码" maxLength={50} showCount />
          </Form.Item>

          <Form.Item name="parent_id" label="父组织">
            <TreeSelect
              placeholder="选择父组织（留空为根组织）"
              allowClear
              treeData={convertToTreeData(
                (allOrgs || []).filter((o) => !editingOrg || o.id !== editingOrg.id)
              )}
            />
          </Form.Item>

          <Form.Item
            name="description"
            label="描述"
            rules={[
              { max: 200, message: "描述不能超过 200 个字符" },
            ]}
          >
            <Input.TextArea rows={3} placeholder="请输入组织描述" maxLength={200} showCount />
          </Form.Item>

          <Form.Item name="sort_order" label="排序序号">
            <InputNumber min={0} max={9999} style={{ width: "100%" }} placeholder="数字越小越靠前" />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}