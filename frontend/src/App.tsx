/**
 * App.tsx - 应用根组件
 * 定义路由配置和页面布局
 */
import { useEffect } from "react";
import { Routes, Route, Navigate } from "react-router-dom";
import { useAuthStore } from "./stores/authStore";
import MainLayout from "./components/MainLayout";
import ProtectedRoute from "./components/ProtectedRoute";
import LoginPage from "./pages/Login";
import DashboardPage from "./pages/Dashboard";
import UserListPage from "./pages/users/UserList";
import RoleListPage from "./pages/roles/RoleList";
import OrganizationListPage from "./pages/organizations/OrganizationList";
import ApiKeyListPage from "./pages/apikeys/ApiKeyList";
import AiConfigPage from "./pages/aiconfig/AiConfig";
import AiChatPage from "./pages/aichat/AiChat";
import TestCaseListPage from "./pages/testcases/TestCaseList";

export default function App() {
  const restoreSession = useAuthStore((s) => s.restoreSession);

  // 应用初始化时恢复登录状态
  useEffect(() => {
    restoreSession();
  }, [restoreSession]);

  return (
    <Routes>
      {/* 登录页：不需要布局 */}
      <Route path="/login" element={<LoginPage />} />

      {/* 受保护的路由：需要登录才能访问 */}
      <Route
        element={
          <ProtectedRoute>
            <MainLayout />
          </ProtectedRoute>
        }
      >
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/users" element={<UserListPage />} />
        <Route path="/roles" element={<RoleListPage />} />
        <Route path="/organizations" element={<OrganizationListPage />} />
        <Route path="/apikeys" element={<ApiKeyListPage />} />
        <Route path="/ai-config" element={<AiConfigPage />} />
        <Route path="/ai-chat" element={<AiChatPage />} />
        <Route path="/test-cases" element={<TestCaseListPage />} />
      </Route>

      {/* 未匹配路由重定向到首页 */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}