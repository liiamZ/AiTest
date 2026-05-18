/**
 * authStore.ts - 认证状态管理 (Zustand)
 * 管理用户登录状态、Token 和用户信息
 */
import { create } from "zustand";

/** 用户基本信息 */
interface UserInfo {
  id: string;
  username: string;
  email: string;
  is_superuser: boolean;
}

/** 认证状态接口 */
interface AuthState {
  token: string | null;
  userInfo: UserInfo | null;
  isAuthenticated: boolean;
  isInitialized: boolean;
  /** 登录：保存 Token 和用户信息 */
  login: (token: string, userInfo: UserInfo) => void;
  /** 登出：清除所有认证信息 */
  logout: () => void;
  /** 从 localStorage 恢复登录状态 */
  restoreSession: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  token: null,
  userInfo: null,
  isAuthenticated: false,
  isInitialized: false,

  login: (token: string, userInfo: UserInfo) => {
    localStorage.setItem("access_token", token);
    localStorage.setItem("user_info", JSON.stringify(userInfo));
    set({ token, userInfo, isAuthenticated: true, isInitialized: true });
  },

  logout: () => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("user_info");
    set({ token: null, userInfo: null, isAuthenticated: false, isInitialized: true });
  },

  restoreSession: () => {
    const token = localStorage.getItem("access_token");
    const userInfoStr = localStorage.getItem("user_info");
    if (token && userInfoStr) {
      try {
        const userInfo = JSON.parse(userInfoStr) as UserInfo;
        set({ token, userInfo, isAuthenticated: true, isInitialized: true });
      } catch {
        localStorage.removeItem("access_token");
        localStorage.removeItem("user_info");
        set({ token: null, userInfo: null, isAuthenticated: false, isInitialized: true });
      }
    } else {
      set({ token: null, userInfo: null, isAuthenticated: false, isInitialized: true });
    }
  },
}));