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
  App,
} from "antd";
import { UserOutlined, LockOutlined } from "@ant-design/icons";
import { useMutation } from "@tanstack/react-query";
import { AxiosError } from "axios";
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

/** FastAPI 422 校验错误单项 */
interface ValidationErrorItem {
  loc: (string | number)[];
  msg: string;
  type: string;
}

export default function LoginPage() {
  const [form] = Form.useForm<LoginFormValues>();
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const login = useAuthStore((s) => s.login);
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  const isInitialized = useAuthStore((s) => s.isInitialized);
  const { message } = App.useApp();

  if (isInitialized && isAuthenticated) {
    return <Navigate to="/dashboard" replace />;
  }

  // 登录请求 mutation
  const loginMutation = useMutation({
    mutationFn: async (values: LoginFormValues) => {
      const { data } = await api.post<LoginResponse>(
        "/auth/login",
        values,
        { skipErrorToast: true } as Record<string, unknown>
      );
      return data;
    },
    onSuccess: (data) => {
      login(data.access_token, {
        id: data.user.id,
        username: data.user.username,
        email: data.user.email,
        is_superuser: data.user.is_superuser,
      });
      message.success("登录成功");

      const redirect = searchParams.get("redirect") || "/dashboard";
      navigate(redirect, { replace: true });
    },
    onError: (error: AxiosError<{ detail: string | ValidationErrorItem[] }>) => {
      const status = error.response?.status;

      if (status === 422) {
        const detail = error.response?.data?.detail;
        if (Array.isArray(detail)) {
          const fieldErrors: Record<string, string> = {};
          const messages: string[] = [];
          for (const item of detail) {
            const loc = item.loc;
            const fieldName = loc[loc.length - 1];
            if (typeof fieldName === "string") {
              fieldErrors[fieldName] = item.msg;
            }
            messages.push(item.msg);
          }
          form.setFields(
            Object.entries(fieldErrors).map(([name, errors]) => ({
              name: name as keyof LoginFormValues,
              errors: [errors],
            }))
          );
          message.error(messages.join("；"));
        } else {
          message.error("请求参数校验失败");
        }
        return;
      }

      if (status === 401) {
        message.error("用户名或密码错误");
        return;
      }

      if (status === 403) {
        message.error("账户已被禁用，请联系管理员");
        return;
      }

      if (status === 500) {
        message.error("服务器内部错误，请稍后重试");
        return;
      }

      if (!error.response) {
        message.error("网络连接失败，请检查网络");
        return;
      }

      message.error("登录失败，请重试");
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