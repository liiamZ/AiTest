/**
 * TestCaseList.tsx - 用例管理页面
 * 支持模块树管理、用例 CRUD、批量操作、批量导入、AI 联动同步、用例详情导航
 */
import { Key, useState } from "react";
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
  Row,
  Col,
  Tooltip,
  App,
  Tree,
  Breadcrumb,
  Card,
  Empty,
  Upload,
  Tabs,
} from "antd";
import {
  PlusOutlined,
  SearchOutlined,
  DeleteOutlined,
  EditOutlined,
  FolderOutlined,
  FolderAddOutlined,
  FileTextOutlined,
  FileAddOutlined,
  ReloadOutlined,
  ImportOutlined,
  ApiOutlined,
  FolderOpenOutlined,
  ArrowLeftOutlined,
  ArrowRightOutlined,
} from "@ant-design/icons";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import type { DataNode, TreeProps } from "antd/es/tree";
import api from "../../services/api";

const { Text, Title } = Typography;
const { TextArea } = Input;

interface TestCaseModule {
  id: string;
  name: string;
  parent_id: string | null;
  sort_order: number;
  description: string | null;
  children: TestCaseModule[];
  created_at: string;
}

interface TestCaseItem {
  id: string;
  title: string;
  module_id: string | null;
  module_name: string | null;
  priority: string;
  status: string;
  precondition: string | null;
  steps: string | null;
  expected_result: string | null;
  sort_order: number;
  created_at: string;
  updated_at: string;
}

const PRIORITY_MAP: Record<string, { color: string; label: string }> = {
  P0: { color: "red", label: "P0" },
  P1: { color: "orange", label: "P1" },
  P2: { color: "blue", label: "P2" },
  P3: { color: "default", label: "P3" },
};

const STATUS_MAP: Record<string, { color: string; label: string }> = {
  draft: { color: "default", label: "草稿" },
  pending: { color: "processing", label: "待评审" },
  review: { color: "warning", label: "评审中" },
  pass: { color: "success", label: "已通过" },
};

function flatModulesToOptions(modules: TestCaseModule[]): { value: string; label: string }[] {
  let opts: { value: string; label: string }[] = [];
  for (const m of modules) {
    opts.push({ value: m.id, label: m.name });
    if (m.children) opts = opts.concat(flatModulesToOptions(m.children));
  }
  return opts;
}

function modulesToTreeNodes(modules: TestCaseModule[]): DataNode[] {
  return modules.map((m) => ({
    key: m.id,
    title: m.name,
    icon: <FolderOutlined style={{ color: "#faad14" }} />,
    children: m.children?.length > 0 ? modulesToTreeNodes(m.children) : undefined,
    isLeaf: !m.children || m.children.length === 0,
    data: m,
  }));
}

function findModuleName(modules: TestCaseModule[] | undefined, id: string): string {
  if (!modules) return "";
  for (const m of modules) {
    if (m.id === id) return m.name;
    if (m.children) {
      const found = findModuleName(m.children, id);
      if (found) return found;
    }
  }
  return "";
}

export default function TestCaseListPage() {
  const queryClient = useQueryClient();
  const { message } = App.useApp();
  const [form] = Form.useForm();
  const [moduleForm] = Form.useForm();
  const [batchForm] = Form.useForm();

  const [searchKeyword, setSearchKeyword] = useState("");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [selectedModuleId, setSelectedModuleId] = useState<string | null>(null);
  const [priorityFilter, setPriorityFilter] = useState<string | undefined>(undefined);
  const [expandedKeys, setExpandedKeys] = useState<string[]>([]);

  const [selectedRowKeys, setSelectedRowKeys] = useState<Key[]>([]);
  const [batchModalOpen, setBatchModalOpen] = useState(false);
  const [batchActionType, setBatchActionType] = useState<"module" | "priority" | "status" | "delete" | null>(null);

  const [moduleModalOpen, setModuleModalOpen] = useState(false);
  const [editingModule, setEditingModule] = useState<TestCaseModule | null>(null);
  const [parentModuleId, setParentModuleId] = useState<string | null>(null);
  const [treeHoverNode, setTreeHoverNode] = useState<string | null>(null);

  const [caseModalOpen, setCaseModalOpen] = useState(false);
  const [editingCase, setEditingCase] = useState<TestCaseItem | null>(null);

  const [detailModalOpen, setDetailModalOpen] = useState(false);
  const [detailCaseId, setDetailCaseId] = useState<string | null>(null);
  const [navigateInfo, setNavigateInfo] = useState<{
    prev_id: string | null;
    next_id: string | null;
    total: number;
  } | null>(null);

  const [importModalOpen, setImportModalOpen] = useState(false);
  const [importJson, setImportJson] = useState("");

  const { data: modules, isLoading: modulesLoading } = useQuery({
    queryKey: ["test-case-modules"],
    queryFn: async () => {
      const { data } = await api.get("/test-cases/modules");
      return data as TestCaseModule[];
    },
  });

  const { data: casesData, isLoading: casesLoading } = useQuery({
    queryKey: ["test-cases", page, pageSize, selectedModuleId, searchKeyword, priorityFilter],
    queryFn: async () => {
      const params: Record<string, unknown> = { page, page_size: pageSize };
      if (selectedModuleId) params.module_id = selectedModuleId;
      if (searchKeyword) params.keyword = searchKeyword;
      if (priorityFilter) params.priority = priorityFilter;
      const { data } = await api.get("/test-cases", { params });
      return data as { items: TestCaseItem[]; total: number };
    },
  });

  const { data: detailData, isLoading: detailLoading } = useQuery({
    queryKey: ["test-case-detail", detailCaseId],
    queryFn: async () => {
      if (!detailCaseId) return null;
      const [detailRes, navRes] = await Promise.all([
        api.get(`/test-cases/${detailCaseId}`),
        api.get(`/test-cases/${detailCaseId}/navigate`),
      ]);
      setNavigateInfo({ prev_id: navRes.data.prev_id, next_id: navRes.data.next_id, total: navRes.data.total });
      return detailRes.data as TestCaseItem;
    },
    enabled: !!detailCaseId,
  });

  const moduleCreateMutation = useMutation({
    mutationFn: (values: Record<string, unknown>) => api.post("/test-cases/modules", values),
    onSuccess: () => {
      message.success("模块创建成功");
      queryClient.invalidateQueries({ queryKey: ["test-case-modules"] });
      setModuleModalOpen(false);
    },
  });

  const moduleUpdateMutation = useMutation({
    mutationFn: ({ id, values }: { id: string; values: Record<string, unknown> }) =>
      api.put(`/test-cases/modules/${id}`, values),
    onSuccess: () => {
      message.success("模块更新成功");
      queryClient.invalidateQueries({ queryKey: ["test-case-modules"] });
      setModuleModalOpen(false);
    },
  });

  const moduleDeleteMutation = useMutation({
    mutationFn: (id: string) => api.delete(`/test-cases/modules/${id}`),
    onSuccess: () => {
      message.success("模块删除成功");
      queryClient.invalidateQueries({ queryKey: ["test-case-modules"] });
      queryClient.invalidateQueries({ queryKey: ["test-cases"] });
    },
  });

  const caseCreateMutation = useMutation({
    mutationFn: (values: Record<string, unknown>) => api.post("/test-cases", values),
    onSuccess: () => {
      message.success("用例创建成功");
      queryClient.invalidateQueries({ queryKey: ["test-cases"] });
      setCaseModalOpen(false);
    },
  });

  const caseUpdateMutation = useMutation({
    mutationFn: ({ id, values }: { id: string; values: Record<string, unknown> }) =>
      api.put(`/test-cases/${id}`, values),
    onSuccess: () => {
      message.success("用例更新成功");
      queryClient.invalidateQueries({ queryKey: ["test-cases"] });
      queryClient.invalidateQueries({ queryKey: ["test-case-detail"] });
      setCaseModalOpen(false);
    },
  });

  const caseDeleteMutation = useMutation({
    mutationFn: (id: string) => api.delete(`/test-cases/${id}`),
    onSuccess: () => {
      message.success("用例删除成功");
      queryClient.invalidateQueries({ queryKey: ["test-cases"] });
    },
  });

  const batchUpdateMutation = useMutation({
    mutationFn: (values: { case_ids: string[]; module_id?: string; priority?: string; status?: string }) =>
      api.put("/test-cases/batch-update", values),
    onSuccess: (res) => {
      message.success(`已修改 ${res.data.affected_count} 条用例`);
      queryClient.invalidateQueries({ queryKey: ["test-cases"] });
      setSelectedRowKeys([]);
      setBatchModalOpen(false);
    },
  });

  const batchDeleteMutation = useMutation({
    mutationFn: (case_ids: string[]) => api.post("/test-cases/batch-delete", { case_ids }),
    onSuccess: (res) => {
      message.success(`已删除 ${res.data.affected_count} 条用例`);
      queryClient.invalidateQueries({ queryKey: ["test-cases"] });
      setSelectedRowKeys([]);
    },
  });

  const batchImportMutation = useMutation({
    mutationFn: (values: { module_id: string | null; items: Record<string, unknown>[] }) =>
      api.post("/test-cases/batch-import", values),
    onSuccess: (data) => {
      message.success(`导入完成：成功 ${data.data.success_count} 条，失败 ${data.data.fail_count} 条`);
      queryClient.invalidateQueries({ queryKey: ["test-cases"] });
      setImportModalOpen(false);
      setImportJson("");
    },
    onError: () => message.error("导入失败，请检查 JSON 格式"),
  });

  const handleTreeSelect: TreeProps["onSelect"] = (keys) => {
    if (keys.length > 0) { setSelectedModuleId(keys[0] as string); setPage(1); }
    else { setSelectedModuleId(null); }
  };

  const openCreateModule = (parentId: string | null = null) => {
    setEditingModule(null); setParentModuleId(parentId); moduleForm.resetFields();
    if (parentId) moduleForm.setFieldsValue({ parent_id: parentId });
    setModuleModalOpen(true);
  };

  const openEditModule = (module: TestCaseModule) => {
    setEditingModule(module); setParentModuleId(module.parent_id);
    moduleForm.setFieldsValue({ name: module.name, description: module.description });
    setModuleModalOpen(true);
  };

  const handleModuleSubmit = (values: Record<string, unknown>) => {
    editingModule
      ? moduleUpdateMutation.mutate({ id: editingModule.id, values })
      : moduleCreateMutation.mutate({ ...values, parent_id: parentModuleId });
  };

  const openCreateCase = (moduleId: string | null = null) => {
    setEditingCase(null); form.resetFields();
    form.setFieldsValue({ priority: "P2", module_id: moduleId || selectedModuleId });
    setCaseModalOpen(true);
  };

  const openEditCase = (record: TestCaseItem) => {
    setEditingCase(record);
    form.setFieldsValue({
      title: record.title, module_id: record.module_id, priority: record.priority,
      status: record.status, precondition: record.precondition,
      steps: record.steps, expected_result: record.expected_result,
    });
    setCaseModalOpen(true);
  };

  const handleCaseSubmit = (values: Record<string, unknown>) => {
    editingCase
      ? caseUpdateMutation.mutate({ id: editingCase.id, values })
      : caseCreateMutation.mutate(values);
  };

  const openDetail = (caseId: string) => { setDetailCaseId(caseId); setDetailModalOpen(true); };
  const navigateToCase = (caseId: string | null) => { if (caseId) setDetailCaseId(caseId); };

  const handleBatchAction = () => {
    if (selectedRowKeys.length === 0) { message.warning("请先选择用例"); return; }
    batchForm.resetFields();
    setBatchActionType(null);
    setBatchModalOpen(true);
  };

  const doBatchSubmit = (values: Record<string, unknown>) => {
    const caseIds = selectedRowKeys.map(String);
    if (batchActionType === "delete") {
      batchDeleteMutation.mutate(caseIds);
      return;
    }
    batchUpdateMutation.mutate({
      case_ids: caseIds,
      module_id: batchActionType === "module" ? (values.module_id as string) : undefined,
      priority: batchActionType === "priority" ? (values.priority as string) : undefined,
      status: batchActionType === "status" ? (values.status as string) : undefined,
    });
  };

  const handleBatchImport = () => {
    try {
      const parsed = JSON.parse(importJson);
      if (!Array.isArray(parsed)) { message.error("JSON 必须是数组格式"); return; }
      batchImportMutation.mutate({
        module_id: selectedModuleId,
        items: parsed.map((item: Record<string, string>) => ({
          title: item.title || item.用例标题 || "",
          priority: item.priority || item.优先级 || "P2",
          precondition: item.precondition || item.前置条件 || "",
          steps: item.steps || item.测试步骤 || "",
          expected_result: item.expected_result || item.预期结果 || "",
        })),
      });
    } catch { message.error("JSON 格式解析失败"); }
  };

  const columns = [
    { title: "#", dataIndex: "sort_order", key: "sort_order", width: 50 },
    {
      title: "用例标题", dataIndex: "title", key: "title", ellipsis: true,
      render: (v: string, r: TestCaseItem) => <a onClick={() => openDetail(r.id)}>{v}</a>,
    },
    {
      title: "所属模块", dataIndex: "module_name", key: "module_name", width: 120,
      render: (v: string | null) => v ? <Tag>{v}</Tag> : <Text type="secondary">未分类</Text>,
    },
    {
      title: "优先级", dataIndex: "priority", key: "priority", width: 80,
      render: (v: string) => <Tag color={PRIORITY_MAP[v]?.color || "default"}>{PRIORITY_MAP[v]?.label || v}</Tag>,
    },
    {
      title: "状态", dataIndex: "status", key: "status", width: 90,
      render: (v: string) => <Tag color={STATUS_MAP[v]?.color || "default"}>{STATUS_MAP[v]?.label || v}</Tag>,
    },
    {
      title: "前置条件", dataIndex: "precondition", key: "precondition", width: 120, ellipsis: true,
      render: (v: string | null) => v ? <Text style={{ fontSize: 12 }}>{v.slice(0, 40)}</Text> : <Text type="secondary">-</Text>,
    },
    {
      title: "更新时间", dataIndex: "updated_at", key: "updated_at", width: 170,
      render: (v: string) => v ? new Date(v).toLocaleString("zh-CN") : "-",
    },
    {
      title: "操作", key: "actions", width: 120,
      render: (_: unknown, r: TestCaseItem) => (
        <Space size={4}>
          <Tooltip title="编辑"><Button type="link" size="small" icon={<EditOutlined />} onClick={() => openEditCase(r)} /></Tooltip>
          <Popconfirm title="确定删除此用例？" onConfirm={() => caseDeleteMutation.mutate(r.id)}>
            <Tooltip title="删除"><Button type="link" size="small" danger icon={<DeleteOutlined />} /></Tooltip>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  const treeData = modules ? modulesToTreeNodes(modules) : [];
  const selectedModuleName = selectedModuleId ? findModuleName(modules, selectedModuleId) : null;

  const rowSelection = {
    selectedRowKeys,
    onChange: (keys: Key[]) => setSelectedRowKeys(keys),
  };

  const batchActions = selectedRowKeys.length > 0 ? (
    <Space style={{ marginBottom: 12 }} wrap>
      <Tag color="blue">已选 {selectedRowKeys.length} 项</Tag>
      <Button size="small" onClick={() => { setBatchActionType("module"); setBatchModalOpen(true); }}>
        批量修改模块
      </Button>
      <Button size="small" onClick={() => { setBatchActionType("priority"); setBatchModalOpen(true); }}>
        批量修改优先级
      </Button>
      <Button size="small" onClick={() => { setBatchActionType("status"); setBatchModalOpen(true); }}>
        批量修改状态
      </Button>
      <Popconfirm
        title={`确定删除选中的 ${selectedRowKeys.length} 条用例？`}
        onConfirm={() => batchDeleteMutation.mutate(selectedRowKeys.map(String))}
      >
        <Button size="small" danger icon={<DeleteOutlined />}>批量删除</Button>
      </Popconfirm>
      <Button size="small" onClick={() => setSelectedRowKeys([])}>取消选择</Button>
    </Space>
  ) : null;

  return (
    <div style={{ height: "calc(100vh - 180px)", display: "flex", gap: 16 }}>
      {/* 左侧模块树 */}
      <Card
        size="small"
        title={
          <Space>
            <FolderOpenOutlined style={{ color: "#faad14" }} />
            <span>用例模块</span>
          </Space>
        }
        extra={
          <Space size={4}>
            <Tooltip title="新增根模块">
              <Button type="text" size="small" icon={<FolderAddOutlined />} onClick={() => openCreateModule(null)} />
            </Tooltip>
            <Tooltip title="刷新">
              <Button type="text" size="small" icon={<ReloadOutlined />} onClick={() => queryClient.invalidateQueries({ queryKey: ["test-case-modules"] })} />
            </Tooltip>
          </Space>
        }
        style={{ width: 260, minWidth: 260, overflowY: "auto", display: "flex", flexDirection: "column" }}
        bodyStyle={{ flex: 1, padding: "4px 8px", overflowY: "auto" }}
      >
        {modulesLoading ? (
          <div style={{ textAlign: "center", padding: 20 }}>加载中...</div>
        ) : modules && modules.length > 0 ? (
          <Tree
            showIcon
            treeData={treeData}
            expandedKeys={expandedKeys}
            onExpand={(keys) => setExpandedKeys(keys as string[])}
            onSelect={handleTreeSelect}
            selectedKeys={selectedModuleId ? [selectedModuleId] : []}
            onMouseEnter={(info) => setTreeHoverNode(info.node.key as string)}
            onMouseLeave={() => setTreeHoverNode(null)}
            titleRender={(node) => {
              const isHovered = treeHoverNode === node.key;
              return (
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    width: "100%",
                    paddingRight: 4,
                  }}
                >
                  <span style={{ flex: 1, overflow: "hidden", textOverflow: "ellipsis" }}>
                    {isHovered ? (
                      <span style={{ fontWeight: 500 }}>{node.title as string}</span>
                    ) : (
                      node.title as string
                    )}
                  </span>
                  <Space
                    size={2}
                    style={{
                      flexShrink: 0,
                      marginLeft: 4,
                      opacity: isHovered ? 1 : 0,
                      transition: "opacity 0.2s",
                    }}
                  >
                    <Tooltip title="添加子模块">
                      <Button
                        type="text"
                        size="small"
                        icon={<PlusOutlined />}
                        style={{ color: isHovered ? "#1677ff" : undefined }}
                        onClick={(e) => {
                          e.stopPropagation();
                          openCreateModule(node.key as string);
                        }}
                      />
                    </Tooltip>
                    <Tooltip title="编辑">
                      <Button
                        type="text"
                        size="small"
                        icon={<EditOutlined />}
                        style={{ color: isHovered ? "#1677ff" : undefined }}
                        onClick={(e) => {
                          e.stopPropagation();
                          const mod = (node as unknown as { data: TestCaseModule }).data;
                          if (mod) openEditModule(mod);
                        }}
                      />
                    </Tooltip>
                    <Popconfirm
                      title="确定删除此模块及其子模块？"
                      onConfirm={() => moduleDeleteMutation.mutate(node.key as string)}
                    >
                      <Tooltip title="删除">
                        <Button
                          type="text"
                          size="small"
                          danger
                          icon={<DeleteOutlined />}
                          onClick={(e) => e.stopPropagation()}
                        />
                      </Tooltip>
                    </Popconfirm>
                  </Space>
                </div>
              );
            }}
          />
        ) : (
          <Empty description="暂无模块" image={Empty.PRESENTED_IMAGE_SIMPLE}>
            <Button type="primary" size="small" icon={<FolderAddOutlined />} onClick={() => openCreateModule(null)}>
              创建模块
            </Button>
          </Empty>
        )}
      </Card>

      {/* 右侧表格区域 */}
      <div style={{ flex: 1, display: "flex", flexDirection: "column", minWidth: 0 }}>
        <Row justify="space-between" align="middle" style={{ marginBottom: 8 }}>
          <Col>
            <Space>
              <Breadcrumb
                items={[
                  { title: "全部用例", onClick: () => { setSelectedModuleId(null); setPage(1); } },
                  ...(selectedModuleName ? [{ title: selectedModuleName }] : []),
                ]}
              />
            </Space>
          </Col>
          <Col>
            <Space wrap>
              <Input
                placeholder="搜索用例..."
                prefix={<SearchOutlined />}
                value={searchKeyword}
                onChange={(e) => { setSearchKeyword(e.target.value); setPage(1); }}
                allowClear
                style={{ width: 180 }}
              />
              <Select
                value={priorityFilter}
                onChange={(v) => { setPriorityFilter(v); setPage(1); }}
                placeholder="优先级"
                allowClear
                style={{ width: 90 }}
                options={[{ value: "P0", label: "P0" }, { value: "P1", label: "P1" }, { value: "P2", label: "P2" }, { value: "P3", label: "P3" }]}
              />
              <Button icon={<FileAddOutlined />} onClick={() => openCreateCase()}>新增用例</Button>
              <Button icon={<ImportOutlined />} onClick={() => setImportModalOpen(true)}>批量导入</Button>
            </Space>
          </Col>
        </Row>

        {batchActions}

        <Table
          rowSelection={rowSelection}
          dataSource={casesData?.items || []}
          columns={columns}
          rowKey="id"
          loading={casesLoading}
          size="middle"
          pagination={{
            current: page,
            pageSize,
            total: casesData?.total || 0,
            showSizeChanger: true,
            showTotal: (t) => `共 ${t} 条用例`,
            onChange: (p, ps) => { setPage(p); setPageSize(ps); },
          }}
          style={{ flex: 1 }}
          scroll={{ x: 900 }}
        />
      </div>

      {/* 模块新增/编辑弹窗 */}
      <Modal
        title={editingModule ? "编辑模块" : "新增模块"}
        open={moduleModalOpen}
        onCancel={() => setModuleModalOpen(false)}
        onOk={() => moduleForm.submit()}
        confirmLoading={moduleCreateMutation.isPending || moduleUpdateMutation.isPending}
        destroyOnClose
      >
        <Form form={moduleForm} layout="vertical" onFinish={handleModuleSubmit}>
          <Form.Item name="name" label="模块名称" rules={[{ required: true, message: "请输入模块名称" }]}>
            <Input placeholder="如：登录模块、首页模块" maxLength={200} />
          </Form.Item>
          <Form.Item name="description" label="描述">
            <TextArea rows={2} placeholder="模块描述（可选）" maxLength={500} />
          </Form.Item>
          {!editingModule && parentModuleId && (
            <div style={{ marginBottom: 12, color: "#888", fontSize: 13 }}>
              父模块：{findModuleName(modules, parentModuleId)}
            </div>
          )}
        </Form>
      </Modal>

      {/* 用例新增/编辑弹窗 */}
      <Modal
        title={editingCase ? "编辑用例" : "新增用例"}
        open={caseModalOpen}
        onCancel={() => setCaseModalOpen(false)}
        onOk={() => form.submit()}
        confirmLoading={caseCreateMutation.isPending || caseUpdateMutation.isPending}
        width={700}
        destroyOnClose
      >
        <Form form={form} layout="vertical" onFinish={handleCaseSubmit}>
          <Form.Item name="title" label="用例标题" rules={[{ required: true, message: "请输入用例标题" }]}>
            <Input placeholder="用例标题" maxLength={500} />
          </Form.Item>
          <Row gutter={16}>
            <Col span={12}>
              <Form.Item name="module_id" label="所属模块">
                <Select
                  placeholder="选择模块（可选）"
                  allowClear
                  options={modules ? flatModulesToOptions(modules) : []}
                />
              </Form.Item>
            </Col>
            <Col span={6}>
              <Form.Item name="priority" label="优先级">
                <Select options={[{ value: "P0", label: "P0 - 最高" }, { value: "P1", label: "P1 - 高" }, { value: "P2", label: "P2 - 中" }, { value: "P3", label: "P3 - 低" }]} />
              </Form.Item>
            </Col>
            <Col span={6}>
              <Form.Item name="status" label="状态">
                <Select options={[{ value: "draft", label: "草稿" }, { value: "pending", label: "待评审" }, { value: "review", label: "评审中" }, { value: "pass", label: "已通过" }]} />
              </Form.Item>
            </Col>
          </Row>
          <Form.Item name="precondition" label="前置条件">
            <TextArea rows={2} placeholder="前置条件（可选）" maxLength={5000} />
          </Form.Item>
          <Form.Item name="steps" label="操作步骤">
            <TextArea rows={4} placeholder="操作步骤" maxLength={10000} />
          </Form.Item>
          <Form.Item name="expected_result" label="预期结果">
            <TextArea rows={2} placeholder="预期结果" maxLength={5000} />
          </Form.Item>
        </Form>
      </Modal>

      {/* 批量操作弹窗 */}
      <Modal
        title={
          batchActionType === "module" ? "批量修改所属模块" :
          batchActionType === "priority" ? "批量修改优先级" :
          batchActionType === "status" ? "批量修改状态" : "批量操作"
        }
        open={batchModalOpen}
        onCancel={() => setBatchModalOpen(false)}
        onOk={() => batchForm.submit()}
        confirmLoading={batchUpdateMutation.isPending}
        destroyOnClose
      >
        <div style={{ marginBottom: 12 }}>
          <Text type="secondary">已选 {selectedRowKeys.length} 条用例</Text>
        </div>
        <Form form={batchForm} layout="vertical" onFinish={doBatchSubmit}>
          {batchActionType === "module" && (
            <Form.Item name="module_id" label="所属模块">
              <Select
                placeholder="选择模块（留空则清除模块）"
                allowClear
                options={modules ? flatModulesToOptions(modules) : []}
              />
            </Form.Item>
          )}
          {batchActionType === "priority" && (
            <Form.Item name="priority" label="优先级" rules={[{ required: true, message: "请选择优先级" }]}>
              <Select options={[{ value: "P0", label: "P0" }, { value: "P1", label: "P1" }, { value: "P2", label: "P2" }, { value: "P3", label: "P3" }]} />
            </Form.Item>
          )}
          {batchActionType === "status" && (
            <Form.Item name="status" label="状态" rules={[{ required: true, message: "请选择状态" }]}>
              <Select options={[{ value: "draft", label: "草稿" }, { value: "pending", label: "待评审" }, { value: "review", label: "评审中" }, { value: "pass", label: "已通过" }]} />
            </Form.Item>
          )}
        </Form>
      </Modal>

      {/* 用例详情弹窗 */}
      <Modal
        title={<Space><ApiOutlined /><span>用例详情</span></Space>}
        open={detailModalOpen}
        onCancel={() => setDetailModalOpen(false)}
        width={750}
        footer={
          <Space style={{ width: "100%", justifyContent: "space-between", display: "flex" }}>
            <Text type="secondary">{navigateInfo ? `${navigateInfo.total} 条用例` : ""}</Text>
            <Space>
              <Button icon={<ArrowLeftOutlined />} disabled={!navigateInfo?.prev_id} onClick={() => navigateToCase(navigateInfo!.prev_id)}>上一条</Button>
              <Button icon={<ArrowRightOutlined />} disabled={!navigateInfo?.next_id} onClick={() => navigateToCase(navigateInfo!.next_id)}>下一条</Button>
              <Button onClick={() => { if (detailData) { openEditCase(detailData); setDetailModalOpen(false); } }}>编辑</Button>
              <Button onClick={() => setDetailModalOpen(false)}>关闭</Button>
            </Space>
          </Space>
        }
        loading={detailLoading}
      >
        {detailData && (
          <div>
            <Title level={4} style={{ marginBottom: 16 }}>{detailData.title}</Title>
            <Row gutter={16} style={{ marginBottom: 12 }}>
              <Col span={8}><Text type="secondary">所属模块：</Text>{detailData.module_name ? <Tag>{detailData.module_name}</Tag> : <Text type="secondary">未分类</Text>}</Col>
              <Col span={8}><Text type="secondary">优先级：</Text><Tag color={PRIORITY_MAP[detailData.priority]?.color || "default"}>{detailData.priority}</Tag></Col>
              <Col span={8}><Text type="secondary">状态：</Text><Tag color={STATUS_MAP[detailData.status]?.color || "default"}>{STATUS_MAP[detailData.status]?.label || detailData.status}</Tag></Col>
            </Row>
            {detailData.precondition && <Card size="small" title="前置条件" style={{ marginBottom: 12 }}><pre style={{ whiteSpace: "pre-wrap", margin: 0 }}>{detailData.precondition}</pre></Card>}
            {detailData.steps && <Card size="small" title="操作步骤" style={{ marginBottom: 12 }}><pre style={{ whiteSpace: "pre-wrap", margin: 0 }}>{detailData.steps}</pre></Card>}
            {detailData.expected_result && <Card size="small" title="预期结果"><pre style={{ whiteSpace: "pre-wrap", margin: 0 }}>{detailData.expected_result}</pre></Card>}
          </div>
        )}
      </Modal>

      {/* 批量导入弹窗 */}
      <Modal
        title="批量导入用例"
        open={importModalOpen}
        onCancel={() => { setImportModalOpen(false); setImportJson(""); }}
        onOk={handleBatchImport}
        confirmLoading={batchImportMutation.isPending}
        width={600}
      >
        <Tabs items={[{
          key: "json", label: "JSON 导入",
          children: (
            <div>
              <Text type="secondary" style={{ marginBottom: 8, display: "block" }}>
                粘贴 JSON 数组，每条用例为一个对象。支持字段：title(必填), priority, precondition, steps, expected_result
              </Text>
              <TextArea
                value={importJson}
                onChange={(e) => setImportJson(e.target.value)}
                rows={12}
                placeholder={`[
  {"title": "登录成功测试", "priority": "P0", "precondition": "已有注册账号", "steps": "1. 打开登录页\\n2. 输入用户名密码\\n3. 点击登录", "expected_result": "登录成功跳转到首页"}
]`}
              />
            </div>
          ),
        }]} />
        {selectedModuleId && <Text type="secondary" style={{ display: "block", marginTop: 8 }}>将导入到模块：{findModuleName(modules, selectedModuleId)}</Text>}
      </Modal>
    </div>
  );
}
