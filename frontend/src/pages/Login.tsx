/**
 * Login.tsx - 登录页面
 * 支持用户名/邮箱登录，登录成功后跳转到仪表盘
 */
import { useState } from "react";
import { useNavigate, useSearchParams, Navigate } from "react-router-dom";
import {
  Card,
  Form,
  Input,
  Button,
  Typography,
  message,
  Space,
} from "antd";
import { UserOutlined, LockOutlined } from "@ant-design/icons";
import { useMutation } from "@tanstack/react-query";
import api from "../services/api";
import { useAuthStore } from "../stores/authStore";

const { Title, Text } = Typography;

/** 登录表单字段 */
interface LoginFormValues {
  username: string;
  password: string;
}

/** 登录响应 */
interface LoginResponse {
  access_token: string;
  token_type: string;
  user: {
    id: string;
    username: string;
    email: string;
    is_active: boolean;
    is_superuser: boolean;
  };
}

export default function LoginPage() {
  const [form] = Form.useForm<LoginFormValues>();
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const login = useAuthStore((s) => s.login);
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  const isInitialized = useAuthStore((s) => s.isInitialized);

  if (isInitialized && isAuthenticated) {
    return <Navigate to="/dashboard" replace />;
  }

  // 登录请求 mutation
  const loginMutation = useMutation({
    mutationFn: async (values: LoginFormValues) => {
      // 使用 URLSearchParams 格式发送（OAuth2 密码流要求）
      const formData = new URLSearchParams();
      formData.append("username", values.username);
      formData.append("password", values.password);

      const { data } = await api.post<LoginResponse>("/auth/login", values);
      return data;
    },
    onSuccess: (data) => {
      // 保存 Token 和用户信息到状态管理
      login(data.access_token, {
        id: data.user.id,
        username: data.user.username,
        email: data.user.email,
        is_superuser: data.user.is_superuser,
      });
      message.success("登录成功");

      // 跳转到重定向页面或仪表盘
      const redirect = searchParams.get("redirect") || "/dashboard";
      navigate(redirect, { replace: true });
    },
    onError: () => {
      message.error("用户名或密码错误");
    },
  });

  // 处理表单提交
  const handleSubmit = (values: LoginFormValues) => {
    loginMutation.mutate(values);
  };

  return (
    <div
      style={{
        minHeight: "100vh",
        display: "flex",
        justifyContent: "center",
        alignItems: "center",
        background: "linear-gradient(135deg, #667eea 0%, #764ba2 100%)",
      }}
    >
      <Card
        style={{
          width: 420,
          boxShadow: "0 8px 32px rgba(0, 0, 0, 0.15)",
          borderRadius: 12,
        }}
      >
        {/* Logo 和标题 */}
        <div style={{ textAlign: "center", marginBottom: 32 }}>
          <Title level={2} style={{ marginBottom: 8, color: "#1677ff" }}>
            AI 测试平台
          </Title>
          <Text type="secondary">智能测试管理，提升效率</Text>
        </div>

        {/* 登录表单 */}
        <Form
          form={form}
          onFinish={handleSubmit}
          size="large"
          autoComplete="off"
        >
          <Form.Item
            name="username"
            rules={[{ required: true, message: "请输入用户名或邮箱" }]}
          >
            <Input
              prefix={<UserOutlined />}
              placeholder="用户名或邮箱"
              autoFocus
            />
          </Form.Item>

          <Form.Item
            name="password"
            rules={[{ required: true, message: "请输入密码" }]}
          >
            <Input.Password
              prefix={<LockOutlined />}
              placeholder="密码"
            />
          </Form.Item>

          <Form.Item style={{ marginBottom: 16 }}>
            <Button
              type="primary"
              htmlType="submit"
              loading={loginMutation.isPending}
              block
            >
              登录
            </Button>
          </Form.Item>

          {/* 注册链接 */}
          <div style={{ textAlign: "center" }}>
            <Text type="secondary">
              还没有账号？请联系管理员创建
            </Text>
          </div>
        </Form>
      </Card>
    </div>
  );
}