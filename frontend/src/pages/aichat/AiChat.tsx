/**
 * AiChat.tsx - AI 大模型对话页面
 * 仿 DeepSeek/Kimi 风格的 AI 对话界面，支持流式响应、文件上传、模型选择
 * 支持多对话历史保存与切换
 */
import { useState, useRef, useEffect, useCallback } from "react";
import {
  Input,
  Button,
  Select,
  Typography,
  Space,
  Tag,
  Upload,
  Avatar,
  Spin,
  Row,
  Col,
  App,
  List,
  Tooltip,
  Popconfirm,
  Image,
  Card,
  Collapse,
  Modal,
  Table,
  Divider,
} from "antd";
import {
  SendOutlined,
  RobotOutlined,
  UserOutlined,
  PaperClipOutlined,
  DeleteOutlined,
  PlusOutlined,
  CopyOutlined,
  FileTextOutlined,
  FilePdfOutlined,
  FileExcelOutlined,
  FileImageOutlined,
  LoadingOutlined,
  ThunderboltOutlined,
  MenuFoldOutlined,
  MenuUnfoldOutlined,
  HistoryOutlined,
  FileAddOutlined,
} from "@ant-design/icons";
import { useQuery, useMutation } from "@tanstack/react-query";
import api from "../../services/api";

const { Text } = Typography;
const { TextArea } = Input;

const STORAGE_KEY = "ai_chat_conversations";

interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  timestamp: number;
  files?: UploadedFile[];
  reasoning?: string;
  reasoning_done?: boolean;
}

interface UploadedFile {
  file_id: string;
  filename: string;
  content_type: string;
  size: number;
  extracted_text: string | null;
  preview_url?: string;
}

function isImageFile(file: UploadedFile): boolean {
  return file.content_type.startsWith("image/");
}

interface AiModelOption {
  id: string;
  name: string;
  provider: string;
  model_name: string;
  is_active: boolean;
}

interface ConversationData {
  id: string;
  title: string;
  messages: ChatMessage[];
  modelId: string;
  backendConversationId: string | null;
  createdAt: number;
}

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function getFileIcon(filename: string) {
  const ext = filename.split(".").pop()?.toLowerCase();
  if (["pdf"].includes(ext || "")) return <FilePdfOutlined style={{ color: "#ff4d4f" }} />;
  if (["xls", "xlsx", "csv"].includes(ext || "")) return <FileExcelOutlined style={{ color: "#52c41a" }} />;
  if (["png", "jpg", "jpeg", "gif", "webp"].includes(ext || "")) return <FileImageOutlined style={{ color: "#1890ff" }} />;
  return <FileTextOutlined />;
}

function loadConversations(): ConversationData[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) return JSON.parse(raw);
  } catch {
    // ignore
  }
  return [];
}

function saveConversations(convs: ConversationData[]): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(convs));
  } catch {
    // ignore
  }
}

function generateTitle(content: string): string {
  return content.slice(0, 30).replace(/\n/g, " ") || "新对话";
}

export default function AiChatPage() {
  const { message } = App.useApp();
  const [conversations, setConversations] = useState<ConversationData[]>(loadConversations);
  const [activeConvId, setActiveConvId] = useState<string | null>(null);
  const [inputValue, setInputValue] = useState("");
  const [selectedModelId, setSelectedModelId] = useState<string | null>(null);
  const [streaming, setStreaming] = useState(false);
  const [uploadedFiles, setUploadedFiles] = useState<UploadedFile[]>([]);
  const [uploading, setUploading] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const abortControllerRef = useRef<AbortController | null>(null);

  const activeConv = conversations.find((c) => c.id === activeConvId) || null;

  const { data: models } = useQuery({
    queryKey: ["ai-models-active"],
    queryFn: async () => {
      const { data } = await api.get("/ai-models/active");
      return data as AiModelOption[];
    },
  });

  const persistConvs = useCallback((updated: ConversationData[]) => {
    setConversations(updated);
    saveConversations(updated);
  }, []);

  useEffect(() => {
    if (conversations.length > 0 && !activeConvId) {
      setActiveConvId(conversations[0].id);
    }
  }, [conversations, activeConvId]);

  useEffect(() => {
    if (activeConv && !selectedModelId) {
      setSelectedModelId(activeConv.modelId);
    }
  }, [activeConv, selectedModelId]);

  useEffect(() => {
    if (models && models.length > 0 && !selectedModelId) {
      setSelectedModelId(models[0].id);
    }
  }, [models, selectedModelId]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [activeConv?.messages]);

  const startNewConversation = () => {
    if (!selectedModelId && models && models.length > 0) {
      setSelectedModelId(models[0].id);
    }
    const newConv: ConversationData = {
      id: crypto.randomUUID(),
      title: "新对话",
      messages: [],
      modelId: selectedModelId || models?.[0]?.id || "",
      backendConversationId: null,
      createdAt: Date.now(),
    };
    const updated = [newConv, ...conversations];
    persistConvs(updated);
    setActiveConvId(newConv.id);
    setUploadedFiles([]);
  };

  const switchConversation = (convId: string) => {
    if (convId === activeConvId) return;
    const conv = conversations.find((c) => c.id === convId);
    if (!conv) return;
    setActiveConvId(convId);
    setSelectedModelId(conv.modelId);
    setUploadedFiles([]);
  };

  const deleteConversation = (convId: string) => {
    const filtered = conversations.filter((c) => c.id !== convId);
    persistConvs(filtered);
    if (activeConvId === convId) {
      setActiveConvId(filtered.length > 0 ? filtered[0].id : null);
    }
  };

  const updateActiveConv = useCallback(
    (updater: (conv: ConversationData) => ConversationData) => {
      if (!activeConvId) return;
      const updated = conversations.map((c) =>
        c.id === activeConvId ? updater(c) : c
      );
      persistConvs(updated);
    },
    [activeConvId, conversations, persistConvs]
  );

  const addMessage = useCallback(
    (msg: Omit<ChatMessage, "id" | "timestamp">) => {
      if (!activeConvId) return null;
      const newMsg: ChatMessage = {
        ...msg,
        id: crypto.randomUUID(),
        timestamp: Date.now(),
      };
      updateActiveConv((conv) => ({
        ...conv,
        messages: [...conv.messages, newMsg],
        title:
          conv.title === "新对话" && msg.role === "user"
            ? generateTitle(msg.content)
            : conv.title,
      }));
      return newMsg;
    },
    [activeConvId, updateActiveConv]
  );

  const handleFileUpload = async (file: File) => {
    setUploading(true);
    try {
      const formData = new FormData();
      formData.append("file", file);
      const { data } = await api.post("/ai-chat/upload", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      const uploadedFile: UploadedFile = {
        ...data,
        preview_url: file.type.startsWith("image/") ? URL.createObjectURL(file) : undefined,
      };
      setUploadedFiles((prev) => [...prev, uploadedFile]);
      message.success(`${file.name} 上传成功`);
    } catch {
      message.error(`文件 ${file.name} 上传失败`);
    } finally {
      setUploading(false);
    }
    return false;
  };

  const removeFile = (fileId: string) => {
    setUploadedFiles((prev) => prev.filter((f) => f.file_id !== fileId));
  };

  const handleSend = async () => {
    const messageText = inputValue.trim();
    if (!messageText && uploadedFiles.length === 0) return;
    if (!selectedModelId) {
      message.warning("请先选择一个 AI 模型");
      return;
    }

    setInputValue("");
    setUploadedFiles([]);
    setStreaming(true);

    const currentFiles = uploadedFiles.length > 0 ? [...uploadedFiles] : undefined;

    const userMsgId = crypto.randomUUID();
    const userMsg: ChatMessage = {
      id: userMsgId,
      role: "user",
      content: messageText || "[文件消息]",
      timestamp: Date.now(),
      files: currentFiles,
    };

    const assistantMsgId = crypto.randomUUID();
    const assistantMsg: ChatMessage = {
      id: assistantMsgId,
      role: "assistant",
      content: "",
      timestamp: Date.now(),
    };

    let targetConvId = activeConvId;
    if (!targetConvId) {
      targetConvId = crypto.randomUUID();
      const newConv: ConversationData = {
        id: targetConvId,
        title: generateTitle(messageText || "新对话"),
        messages: [userMsg, assistantMsg],
        modelId: selectedModelId,
        backendConversationId: null,
        createdAt: Date.now(),
      };
      persistConvs([newConv, ...conversations]);
      setActiveConvId(targetConvId);
    } else {
      updateActiveConv((conv) => ({
        ...conv,
        messages: [...conv.messages, userMsg, assistantMsg],
        title:
          conv.title === "新对话"
            ? generateTitle(messageText || "新对话")
            : conv.title,
      }));
    }

    const formData = new FormData();
    formData.append("model_config_id", selectedModelId);
    formData.append("message", messageText || "请分析上传的文件");

    if (currentFiles && currentFiles.length > 0) {
      formData.append("file_ids", currentFiles.map((f) => f.file_id).join(","));
    }

    const currentConv = conversations.find((c) => c.id === targetConvId);
    const backendCid = currentConv?.backendConversationId || null;
    if (backendCid) {
      formData.append("conversation_id", backendCid);
    }

    abortControllerRef.current = new AbortController();

    const updateConv = (updater: (conv: ConversationData) => ConversationData) => {
      setConversations((prev) => {
        const updated = prev.map((c) =>
          c.id === targetConvId ? updater(c) : c
        );
        saveConversations(updated);
        return updated;
      });
    };

    try {
      const response = await fetch("/api/ai-chat/stream", {
        method: "POST",
        headers: {
          Authorization: `Bearer ${localStorage.getItem("access_token")}`,
        },
        body: formData,
        signal: abortControllerRef.current.signal,
      });

      const reader = response.body?.getReader();
      if (!reader) {
        throw new Error("无法获取响应流");
      }

      const decoder = new TextDecoder();
      let buffer = "";
      let fullContent = "";
      let fullReasoning = "";
      let receivedBackendConvId = backendCid;

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() || "";

        for (const line of lines) {
          if (line.startsWith("data: ")) {
            const data = line.slice(6);
            if (data === "[DONE]") {
              break;
            }
            try {
              const parsed = JSON.parse(data);
              if (parsed.error) {
                updateConv((conv) => ({
                  ...conv,
                  messages: conv.messages.map((m) =>
                    m.id === assistantMsgId
                      ? { ...m, content: `❌ ${parsed.error}` }
                      : m
                  ),
                }));
                break;
              }
              if (parsed.reasoning_done) {
                updateConv((conv) => ({
                  ...conv,
                  messages: conv.messages.map((m) =>
                    m.id === assistantMsgId
                      ? { ...m, reasoning_done: true }
                      : m
                  ),
                }));
              }
              if (parsed.reasoning) {
                fullReasoning += parsed.reasoning;
                updateConv((conv) => ({
                  ...conv,
                  messages: conv.messages.map((m) =>
                    m.id === assistantMsgId
                      ? { ...m, reasoning: fullReasoning }
                      : m
                  ),
                }));
              }
              if (parsed.content) {
                fullContent += parsed.content;
                updateConv((conv) => ({
                  ...conv,
                  messages: conv.messages.map((m) =>
                    m.id === assistantMsgId ? { ...m, content: fullContent } : m
                  ),
                }));
              }
              if (parsed.conversation_id && !receivedBackendConvId) {
                receivedBackendConvId = parsed.conversation_id;
                updateConv((conv) => ({
                  ...conv,
                  backendConversationId: receivedBackendConvId,
                }));
              }
            } catch {
              // skip malformed JSON
            }
          }
        }
      }
    } catch (err: unknown) {
      if ((err as Error).name === "AbortError") {
        updateConv((conv) => ({
          ...conv,
          messages: conv.messages.map((m) =>
            m.id === assistantMsgId
              ? { ...m, content: m.content || "已停止生成" }
              : m
          ),
        }));
      } else {
        updateConv((conv) => ({
          ...conv,
          messages: conv.messages.map((m) =>
            m.id === assistantMsgId
              ? { ...m, content: `❌ 请求失败: ${(err as Error).message}` }
              : m
          ),
        }));
      }
    } finally {
      setStreaming(false);
      abortControllerRef.current = null;
    }
  };

  const handleStopStream = () => {
    abortControllerRef.current?.abort();
  };

  const handleCopy = (text: string) => {
    navigator.clipboard.writeText(text).then(() => message.success("已复制"));
  };

  interface ParsedTestCase {
    key: string;
    title: string;
    precondition: string;
    steps: string;
    expected_result: string;
    priority: string;
  }

  const [syncPreviewOpen, setSyncPreviewOpen] = useState(false);
  const [parsedCases, setParsedCases] = useState<ParsedTestCase[]>([]);

  const syncToTestCaseMutation = useMutation({
    mutationFn: (items: { title: string; steps: string; expected_result: string; priority: string; precondition: string }[]) =>
      api.post("/test-cases/batch-import", { module_id: null, items }),
    onSuccess: (res) => {
      message.success(`已同步 ${res.data.success_count} 条用例到用例管理`);
      setSyncPreviewOpen(false);
    },
    onError: () => {
      message.error("同步失败，请重试");
    },
  });

  const parseTestCasesFromContent = (content: string): ParsedTestCase[] => {
    const cases: ParsedTestCase[] = [];

    const sections = content.split(/^#{1,4}\s+/m);
    if (sections.length > 1) sections.shift();

    const blockPattern = /(?:###?\s*)?(?:测试用例|用例)\s*(\d*)[：:\s]*([\s\S]*?)(?=\n(?:###?\s*)?(?:测试用例|用例)\s*\d*[：:\s]|$)/gi;
    let match;

    while ((match = blockPattern.exec(content)) !== null) {
      const block = match[2] || match[0];
      const { title, precondition, steps, expected, priority } = parseBlock(block);
      if (title) {
        cases.push({
          key: crypto.randomUUID(),
          title,
          precondition,
          steps,
          expected_result: expected,
          priority,
        });
      }
    }

    if (cases.length > 0) return cases;

    const { title, precondition, steps, expected, priority } = parseBlock(content);
    if (title) {
      cases.push({
        key: crypto.randomUUID(),
        title,
        precondition,
        steps: steps || content.slice(0, 5000),
        expected_result: expected,
        priority,
      });
    }

    if (cases.length === 0 && content.trim()) {
      const firstLine = content.trim().split("\n")[0].replace(/^[#*\s\-•\d.]+\s*/, "").trim();
      cases.push({
        key: crypto.randomUUID(),
        title: firstLine.slice(0, 100) || "AI 生成用例",
        precondition: "",
        steps: content.slice(0, 5000),
        expected_result: "",
        priority: "P2",
      });
    }

    return cases;
  };

  function parseBlock(text: string) {
    const trimmed = text.trim();
    const lines = trimmed.split("\n");

    let title = "";
    let precondition = "";
    let steps = "";
    let expected = "";
    let priority = "P2";
    let currentField: "precondition" | "steps" | "expected" | null = null;

    for (let i = 0; i < lines.length; i++) {
      const line = lines[i].trim();
      if (!line) continue;

      const titleMatch = line.match(/^(?:\d+[\.\)、]\s*)?(?:用例标题|测试用例|用例名称|用例|用例名)[：:]\s*(.+)/i);
      const preMatch = line.match(/^(?:前置条件|前置|前提条件|预置条件)[：:]\s*(.+)?/i);
      const stepsMatch = line.match(/^(?:测试步骤|步骤|操作步骤|测试过程|操作过程)[：:]\s*(.+)?/i);
      const expectedMatch = line.match(/^(?:预期结果|期望结果|预期|预期输出|期望输出)[：:]\s*(.+)?/i);
      const priorityMatch = line.match(/^(?:优先级|重要程度)[：:]\s*(P[0123])/i);

      if (titleMatch) {
        title = titleMatch[1].trim();
        currentField = null;
      } else if (preMatch) {
        precondition = preMatch[1] ? preMatch[1].trim() : "";
        currentField = "precondition";
      } else if (stepsMatch) {
        steps = stepsMatch[1] ? stepsMatch[1].trim() : "";
        currentField = "steps";
      } else if (expectedMatch) {
        expected = expectedMatch[1] ? expectedMatch[1].trim() : "";
        currentField = "expected";
      } else if (priorityMatch) {
        priority = priorityMatch[1].toUpperCase();
        currentField = null;
      } else if (currentField === "precondition") {
        precondition += "\n" + line;
      } else if (currentField === "steps") {
        steps += "\n" + line;
      } else if (currentField === "expected") {
        expected += "\n" + line;
      } else if (!title && i === 0) {
        title = line.replace(/^[#*\s\-•\d.]+\s*/, "").trim();
      }
    }

    return {
      title: title.slice(0, 500),
      precondition: precondition.trim(),
      steps: steps.trim(),
      expected: expected.trim(),
      priority,
    };
  }

  const handleSyncToTestCase = (assistantMsg: ChatMessage) => {
    const content = assistantMsg.content;
    if (!content) return;

    const cases = parseTestCasesFromContent(content);

    if (cases.length === 0 || !cases[0].title) {
      message.warning("未识别到用例格式，请确保 AI 回复包含用例标题、操作步骤等字段");
      return;
    }

    setParsedCases(cases);
    setSyncPreviewOpen(true);
  };

  const doSyncConfirmed = () => {
    syncToTestCaseMutation.mutate(
      parsedCases.map((c) => ({
        title: c.title,
        steps: c.steps,
        expected_result: c.expected_result,
        priority: c.priority,
        precondition: c.precondition,
      })),
    );
  };

  const modelOptions = (models || []).map((m) => ({
    value: m.id,
    label: `${m.name} (${m.model_name})`,
  }));

  const sidebarWidth = sidebarCollapsed ? 56 : 260;

  return (
    <>
    <div style={{ height: "calc(100vh - 112px)", display: "flex", gap: 0 }}>
      {/* 对话历史侧边栏 */}
      <div
        style={{
          width: sidebarWidth,
          minWidth: sidebarWidth,
          transition: "all 0.3s ease",
          borderRight: "1px solid #f0f0f0",
          display: "flex",
          flexDirection: "column",
          background: "#fafafa",
          overflow: "hidden",
        }}
      >
        <div
          style={{
            padding: "12px",
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            borderBottom: "1px solid #f0f0f0",
          }}
        >
          {!sidebarCollapsed && (
            <Button
              type="primary"
              icon={<PlusOutlined />}
              onClick={startNewConversation}
              block
            >
              新对话
            </Button>
          )}
          <Button
            type="text"
            icon={sidebarCollapsed ? <MenuUnfoldOutlined /> : <MenuFoldOutlined />}
            onClick={() => setSidebarCollapsed(!sidebarCollapsed)}
            style={{
              marginLeft: sidebarCollapsed ? "auto" : 8,
              marginRight: sidebarCollapsed ? "auto" : 0,
              flexShrink: 0,
            }}
          />
        </div>

        {!sidebarCollapsed && (
          <div style={{ flex: 1, overflowY: "auto", padding: 0 }}>
            <List
              dataSource={conversations}
              locale={{
                emptyText: (
                  <div style={{ padding: "20px 0", textAlign: "center" }}>
                    <Text type="secondary">暂无对话历史</Text>
                    <br />
                    <Button
                      type="link"
                      icon={<PlusOutlined />}
                      onClick={startNewConversation}
                      style={{ marginTop: 8 }}
                    >
                      开始第一个对话
                    </Button>
                  </div>
                ),
              }}
              renderItem={(conv) => (
                <List.Item
                  onClick={() => switchConversation(conv.id)}
                  style={{
                    padding: "10px 12px",
                    cursor: "pointer",
                    background: conv.id === activeConvId ? "#e6f4ff" : "transparent",
                    borderLeft: conv.id === activeConvId ? "3px solid #1677ff" : "3px solid transparent",
                    transition: "background 0.2s",
                    borderRadius: 0,
                  }}
                  onMouseEnter={(e) => {
                    if (conv.id !== activeConvId) {
                      (e.currentTarget as HTMLElement).style.background = "#f0f0f0";
                    }
                  }}
                  onMouseLeave={(e) => {
                    if (conv.id !== activeConvId) {
                      (e.currentTarget as HTMLElement).style.background = "transparent";
                    }
                  }}
                >
                  <div style={{ width: "100%", overflow: "hidden" }}>
                    <div
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        alignItems: "center",
                        marginBottom: 4,
                      }}
                    >
                      <Text
                        ellipsis
                        strong={conv.id === activeConvId}
                        style={{ fontSize: 14, flex: 1, minWidth: 0 }}
                      >
                        {conv.title}
                      </Text>
                      <Popconfirm
                        title="确定删除此对话？"
                        onConfirm={(e) => {
                          e?.stopPropagation();
                          deleteConversation(conv.id);
                        }}
                        onCancel={(e) => e?.stopPropagation()}
                        placement="bottomLeft"
                      >
                        <Button
                          type="text"
                          size="small"
                          danger
                          icon={<DeleteOutlined />}
                          onClick={(e) => e.stopPropagation()}
                          style={{ flexShrink: 0, marginLeft: 4 }}
                        />
                      </Popconfirm>
                    </div>
                    <div style={{ display: "flex", justifyContent: "space-between" }}>
                      <Text type="secondary" style={{ fontSize: 11 }}>
                        {new Date(conv.createdAt).toLocaleDateString("zh-CN", {
                          month: "short",
                          day: "numeric",
                          hour: "2-digit",
                          minute: "2-digit",
                        })}
                      </Text>
                      <Text type="secondary" style={{ fontSize: 11 }}>
                        {conv.messages.length} 条消息
                      </Text>
                    </div>
                  </div>
                </List.Item>
              )}
            />
          </div>
        )}

        {sidebarCollapsed && (
          <div style={{ padding: "8px", display: "flex", flexDirection: "column", gap: 8 }}>
            <Tooltip title="新对话" placement="right">
              <Button
                type="primary"
                icon={<PlusOutlined />}
                onClick={startNewConversation}
                block
              />
            </Tooltip>
            <Tooltip title="对话历史" placement="right">
              <Button
                type="text"
                icon={<HistoryOutlined />}
                onClick={() => setSidebarCollapsed(false)}
                block
              />
            </Tooltip>
          </div>
        )}
      </div>

      {/* 右侧对话区域 */}
      <div style={{ flex: 1, display: "flex", flexDirection: "column", minWidth: 0 }}>
        {/* 顶部工具栏 */}
        <Row justify="space-between" align="middle" style={{ marginBottom: 16, padding: "0 4px" }}>
          <Col>
            <Space>
              <Typography.Title level={4} style={{ margin: 0 }}>
                {activeConv ? activeConv.title : "AI 助手"}
              </Typography.Title>
              {activeConv?.backendConversationId && (
                <Tag color="blue">对话 #{activeConv.backendConversationId.slice(0, 8)}</Tag>
              )}
            </Space>
          </Col>
          <Col>
            <Space>
              <Select
                value={selectedModelId}
                onChange={(val) => {
                  setSelectedModelId(val);
                  if (activeConvId) {
                    updateActiveConv((conv) => ({ ...conv, modelId: val }));
                  }
                }}
                options={modelOptions}
                placeholder="选择模型"
                style={{ width: 260 }}
                size="middle"
              />
            </Space>
          </Col>
        </Row>

        {/* 消息列表 */}
        <div
          style={{
            flex: 1,
            overflowY: "auto",
            padding: "16px 8px",
            background: "#f7f8fa",
            borderRadius: 12,
            marginBottom: 16,
          }}
        >
          {!activeConv || activeConv.messages.length === 0 ? (
            <div
              style={{
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                justifyContent: "center",
                height: "100%",
                color: "#999",
              }}
            >
              <RobotOutlined style={{ fontSize: 64, marginBottom: 16, color: "#d9d9d9" }} />
              <Text type="secondary" style={{ fontSize: 16 }}>
                选择一个模型，开始对话
              </Text>
              <Text type="secondary" style={{ fontSize: 13, marginTop: 8 }}>
                支持 PDF、Word、Excel、图片、代码等文件上传与分析
              </Text>
              <Button
                type="primary"
                icon={<PlusOutlined />}
                onClick={startNewConversation}
                style={{ marginTop: 20 }}
              >
                开始新对话
              </Button>
            </div>
          ) : (
            activeConv.messages.map((msg) => (
              <div
                key={msg.id}
                style={{
                  display: "flex",
                  flexDirection: msg.role === "user" ? "row-reverse" : "row",
                  marginBottom: 20,
                  padding: "0 8px",
                }}
              >
                <Avatar
                  icon={msg.role === "user" ? <UserOutlined /> : <RobotOutlined />}
                  style={{
                    backgroundColor: msg.role === "user" ? "#1677ff" : "#52c41a",
                    flexShrink: 0,
                  }}
                />
                <div
                  style={{
                    maxWidth: "75%",
                    marginLeft: msg.role === "user" ? 0 : 12,
                    marginRight: msg.role === "user" ? 12 : 0,
                  }}
                >
                  {msg.role === "assistant" && (msg.reasoning || (!msg.content && !msg.reasoning_done)) && (
                    <Collapse
                      ghost
                      size="small"
                      items={[
                        {
                          key: "reasoning",
                          label: (
                            <Space size={4}>
                              <ThunderboltOutlined style={{ color: "#8c8c8c" }} />
                              <Text type="secondary" style={{ fontSize: 12 }}>
                                {msg.reasoning_done
                                  ? `思考过程（${msg.reasoning?.length || 0} 字）`
                                  : "正在思考..."}
                              </Text>
                              {!msg.reasoning_done && <Spin size="small" />}
                            </Space>
                          ),
                          children: (
                            <div
                              style={{
                                maxHeight: 300,
                                overflowY: "auto",
                                whiteSpace: "pre-wrap",
                                wordBreak: "break-word",
                                fontSize: 13,
                                color: "#666",
                                lineHeight: 1.8,
                                padding: "8px 12px",
                                background: "#f9f9f9",
                                borderRadius: 8,
                                border: "1px solid #eee",
                              }}
                            >
                              {msg.reasoning || "正在等待模型思考..."}
                            </div>
                          ),
                        },
                      ]}
                      style={{
                        marginBottom: 6,
                        background: "transparent",
                      }}
                    />
                  )}
                  <div
                    style={{
                      background: msg.role === "user" ? "#1677ff" : "#fff",
                      color: msg.role === "user" ? "#fff" : "#333",
                      padding: "12px 16px",
                      borderRadius: msg.role === "user"
                        ? "16px 16px 4px 16px"
                        : "16px 16px 16px 4px",
                      boxShadow: "0 1px 3px rgba(0,0,0,0.08)",
                      wordBreak: "break-word",
                      whiteSpace: "pre-wrap",
                      lineHeight: 1.7,
                    }}
                  >
                    {msg.role === "assistant" && msg.content
                      ? msg.content
                      : msg.role === "assistant" && !msg.content && !msg.reasoning
                        ? <Spin indicator={<LoadingOutlined />} size="small" />
                        : msg.role === "assistant" && !msg.content && msg.reasoning
                          ? null
                          : msg.content}

                    {msg.files && msg.files.length > 0 && (
                      <div style={{ marginTop: 8 }}>
                        {msg.files.map((f) => (
                          <div key={f.file_id} style={{ marginBottom: 6 }}>
                            {isImageFile(f) && f.preview_url ? (
                              <Image
                                src={f.preview_url}
                                alt={f.filename}
                                width={120}
                                style={{ borderRadius: 8, objectFit: "cover" }}
                                preview={{ mask: "点击查看" }}
                              />
                            ) : (
                              <Tag
                                icon={getFileIcon(f.filename)}
                                style={{ marginBottom: 4, background: "rgba(255,255,255,0.2)" }}
                              >
                                {f.filename} ({formatFileSize(f.size)})
                              </Tag>
                            )}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  {msg.role === "assistant" && msg.content && (
                    <Space style={{ marginTop: 4, marginLeft: 4 }} size={4}>
                      <Button type="link" size="small" icon={<CopyOutlined />} onClick={() => handleCopy(msg.content)}>
                        复制
                      </Button>
                      <Button
                        type="link"
                        size="small"
                        icon={<FileAddOutlined />}
                        onClick={() => handleSyncToTestCase(msg)}
                        loading={syncToTestCaseMutation.isPending}
                      >
                        同步到用例
                      </Button>
                    </Space>
                  )}
                </div>
              </div>
            ))
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* 已上传文件列表 */}
        {uploadedFiles.length > 0 && (
          <div
            style={{
              padding: "10px 12px",
              background: "#fafafa",
              borderRadius: "8px 8px 0 0",
              border: "1px solid #f0f0f0",
              borderBottom: "none",
            }}
          >
            <Text type="secondary" style={{ fontSize: 12, marginBottom: 8, display: "block" }}>
              已上传 {uploadedFiles.length} 个文件（将随消息发送给 AI）
            </Text>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 8, alignItems: "flex-start" }}>
              {uploadedFiles.map((f) => (
                <div
                  key={f.file_id}
                  style={{
                    position: "relative",
                    borderRadius: 8,
                    overflow: "hidden",
                    border: "1px solid #e8e8e8",
                    background: "#fff",
                  }}
                >
                  {isImageFile(f) && f.preview_url ? (
                    <div style={{ width: 100, height: 100 }}>
                      <Image
                        src={f.preview_url}
                        alt={f.filename}
                        width={100}
                        height={100}
                        preview={{ mask: "预览" }}
                        style={{ objectFit: "cover" }}
                      />
                    </div>
                  ) : (
                    <div
                      style={{
                        width: 100,
                        height: 100,
                        display: "flex",
                        flexDirection: "column",
                        alignItems: "center",
                        justifyContent: "center",
                        background: "#f5f5f5",
                      }}
                    >
                      <span style={{ fontSize: 28 }}>{getFileIcon(f.filename)}</span>
                      <Text
                        ellipsis
                        style={{ fontSize: 10, maxWidth: 80, textAlign: "center", marginTop: 4 }}
                      >
                        {f.filename}
                      </Text>
                    </div>
                  )}
                  <div
                    style={{
                      padding: "2px 6px",
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      background: "#fff",
                    }}
                  >
                    <Text ellipsis style={{ fontSize: 11, maxWidth: 60 }}>
                      {f.filename}
                    </Text>
                    <Button
                      type="text"
                      size="small"
                      danger
                      icon={<DeleteOutlined />}
                      onClick={() => removeFile(f.file_id)}
                      style={{ fontSize: 12, minWidth: 20, height: 20, padding: 0 }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* 输入区域 */}
        <div
          style={{
            background: "#fff",
            borderRadius: "0 0 12px 12px",
            border: "1px solid #e8e8e8",
            padding: "12px 16px 8px",
            boxShadow: "0 -2px 8px rgba(0,0,0,0.04)",
          }}
        >
          <TextArea
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            onPressEnter={(e) => {
              if (!e.shiftKey) {
                e.preventDefault();
                handleSend();
              }
            }}
            placeholder="输入您的问题，Shift+Enter 换行，Enter 发送...\n支持上传图片（AI 视觉识别）、PDF、Word、Excel 等文件"
            autoSize={{ minRows: 1, maxRows: 6 }}
            variant="borderless"
            style={{ resize: "none", fontSize: 15 }}
            disabled={streaming}
          />
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              marginTop: 4,
            }}
          >
            <Upload
              beforeUpload={(file) => {
                handleFileUpload(file);
                return false;
              }}
              showUploadList={false}
              disabled={uploading || streaming}
            >
              <Button
                type="text"
                icon={uploading ? <LoadingOutlined spin /> : <PaperClipOutlined />}
                disabled={uploading || streaming}
              >
                上传文件
              </Button>
            </Upload>
            <Space>
              <Text type="secondary" style={{ fontSize: 12 }}>
                Enter 发送 / Shift+Enter 换行
              </Text>
              {streaming ? (
                <Button
                  type="primary"
                  danger
                  icon={<DeleteOutlined />}
                  onClick={handleStopStream}
                >
                  停止
                </Button>
              ) : (
                <Button
                  type="primary"
                  icon={<SendOutlined />}
                  onClick={handleSend}
                  disabled={!inputValue.trim() && uploadedFiles.length === 0}
                >
                  发送
                </Button>
              )}
            </Space>
          </div>
        </div>
      </div>
    </div>

    {/* 同步用例预览确认弹窗 */}
    <Modal
      title={
        <Space>
          <FileAddOutlined />
          <span>同步用例到用例管理</span>
        </Space>
      }
      open={syncPreviewOpen}
      onCancel={() => setSyncPreviewOpen(false)}
      onOk={doSyncConfirmed}
      confirmLoading={syncToTestCaseMutation.isPending}
      okText="确认同步"
      cancelText="取消"
      width={900}
    >
      <div style={{ marginBottom: 12 }}>
        <Text type="secondary">
          已识别 {parsedCases.length} 条测试用例，请确认后同步到用例管理
        </Text>
      </div>
      <Table<ParsedTestCase>
        dataSource={parsedCases}
        rowKey="key"
        size="small"
        pagination={false}
        scroll={{ y: 400 }}
        columns={[
          {
            title: "#",
            width: 40,
            render: (_: unknown, __: ParsedTestCase, i: number) => i + 1,
          },
          {
            title: "用例标题",
            dataIndex: "title",
            key: "title",
            width: 180,
            ellipsis: true,
          },
          {
            title: "前置条件",
            dataIndex: "precondition",
            key: "precondition",
            width: 150,
            ellipsis: true,
            render: (v: string) =>
              v ? <Text style={{ fontSize: 12 }}>{v.slice(0, 60)}</Text> : <Text type="secondary">-</Text>,
          },
          {
            title: "操作步骤",
            dataIndex: "steps",
            key: "steps",
            ellipsis: true,
            render: (v: string) => (
              <Text style={{ fontSize: 12, whiteSpace: "pre-wrap" }}>
                {v?.slice(0, 150)}
                {v && v.length > 150 ? "..." : ""}
              </Text>
            ),
          },
          {
            title: "预期结果",
            dataIndex: "expected_result",
            key: "expected_result",
            width: 140,
            ellipsis: true,
            render: (v: string) =>
              v ? <Text style={{ fontSize: 12 }}>{v.slice(0, 80)}</Text> : <Text type="secondary">-</Text>,
          },
          {
            title: "优先级",
            dataIndex: "priority",
            key: "priority",
            width: 70,
            render: (v: string) => (
              <Tag
                color={
                  v === "P0" ? "red" : v === "P1" ? "orange" : v === "P2" ? "blue" : "default"
                }
              >
                {v}
              </Tag>
            ),
          },
        ]}
      />
    </Modal>
    </>
  );
}
