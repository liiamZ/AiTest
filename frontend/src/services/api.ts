/**
 * api.ts - Axios 实例与请求/响应拦截器
 * 统一管理 API 请求的基础配置、Token 注入和错误处理
 */
import axios, { AxiosError, InternalAxiosRequestConfig } from "axios";
import { message } from "antd";

interface CustomRequestConfig extends InternalAxiosRequestConfig {
  skipErrorToast?: boolean;
}

// 创建 Axios 实例，配置基础 URL 和超时时间
const api = axios.create({
  baseURL: "/api",
  timeout: 30000,
  headers: {
    "Content-Type": "application/json",
  },
});

// 请求拦截器：自动从 localStorage 获取 Token 并注入请求头
api.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const token = localStorage.getItem("access_token");
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error: AxiosError) => {
    return Promise.reject(error);
  }
);

// 响应拦截器：统一处理错误响应
api.interceptors.response.use(
  (response) => {
    return response;
  },
  (error: AxiosError<{ detail: string | unknown[] }>) => {
    const config = error.config as CustomRequestConfig | undefined;
    const status = error.response?.status;
    const detail = error.response?.data?.detail;

    switch (status) {
      case 401: {
        const currentPath = window.location.pathname;
        localStorage.removeItem("access_token");
        localStorage.removeItem("user_info");
        if (currentPath !== "/login") {
          window.location.href = "/login";
        }
        if (!config?.skipErrorToast) {
          message.error("登录已过期，请重新登录");
        }
        break;
      }
      case 403:
        if (!config?.skipErrorToast) {
          message.error("权限不足，无法执行此操作");
        }
        break;
      case 404:
        if (!config?.skipErrorToast) {
          message.error("请求的资源不存在");
        }
        break;
      case 422: {
        if (!config?.skipErrorToast) {
          const data = error.response?.data as Record<string, unknown>;
          const msg = (data?.detail as string) || "请求参数校验失败";
          message.error(msg);
        }
        break;
      }
      case 500:
        if (!config?.skipErrorToast) {
          message.error(`服务器错误: ${detail}`);
        }
        break;
      default:
        if (!config?.skipErrorToast) {
          if (!error.response) {
            message.error("网络连接失败，请检查网络");
          } else if (typeof detail === "string") {
            message.error(detail);
          } else {
            message.error("请求失败");
          }
        }
    }

    return Promise.reject(error);
  }
);

export type { CustomRequestConfig };
export default api;