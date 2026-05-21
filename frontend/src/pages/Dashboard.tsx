/**
 * Dashboard.tsx - 仪表盘页面
 * 展示系统概览统计信息
 */
import { Card, Col, Row, Statistic, Typography } from "antd";
import {
  UserOutlined,
  SafetyCertificateOutlined,
  ApartmentOutlined,
  RobotOutlined,
  CheckCircleOutlined,
  FileTextOutlined,
} from "@ant-design/icons";
import { useQuery } from "@tanstack/react-query";
import api from "../services/api";

const { Title } = Typography;

/** 仪表盘统计数据接口 */
interface DashboardStats {
  users_count: number;
  roles_count: number;
  organizations_count: number;
  ai_models_count: number;
  test_cases_count: number;
}

export default function DashboardPage() {
  // 获取仪表盘统计数据
  const { data: stats, isLoading } = useQuery<DashboardStats>({
    queryKey: ["dashboard-stats"],
    queryFn: async () => {
      const { data } = await api.get("/dashboard/stats");
      return data;
    },
  });

  return (
    <div>
      <Title level={4} style={{ marginBottom: 24 }}>
        仪表盘
      </Title>

      {/* 统计卡片 */}
      <Row gutter={[16, 16]}>
        <Col xs={24} sm={12} md={8} lg={24/5}>
          <Card loading={isLoading}>
            <Statistic
              title="用户总数"
              value={stats?.users_count || 0}
              prefix={<UserOutlined />}
              valueStyle={{ color: "#1677ff" }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} md={8} lg={24/5}>
          <Card loading={isLoading}>
            <Statistic
              title="角色总数"
              value={stats?.roles_count || 0}
              prefix={<SafetyCertificateOutlined />}
              valueStyle={{ color: "#52c41a" }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} md={8} lg={24/5}>
          <Card loading={isLoading}>
            <Statistic
              title="组织总数"
              value={stats?.organizations_count || 0}
              prefix={<ApartmentOutlined />}
              valueStyle={{ color: "#faad14" }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} md={8} lg={24/5}>
          <Card loading={isLoading}>
            <Statistic
              title="AI 模型配置"
              value={stats?.ai_models_count || 0}
              prefix={<RobotOutlined />}
              valueStyle={{ color: "#eb2f96" }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} md={8} lg={24/5}>
          <Card loading={isLoading}>
            <Statistic
              title="测试用例"
              value={stats?.test_cases_count || 0}
              prefix={<FileTextOutlined />}
              valueStyle={{ color: "#13c2c2" }}
            />
          </Card>
        </Col>
      </Row>

      {/* 后端状态卡片 */}
      <Row gutter={[16, 16]} style={{ marginTop: 24 }}>
        <Col span={24}>
          <Card title="系统状态">
            <Row gutter={16}>
              <Col span={8}>
                <Statistic
                  title="后端服务"
                  value="运行中"
                  prefix={<CheckCircleOutlined />}
                  valueStyle={{ color: "#52c41a" }}
                />
              </Col>
              <Col span={8}>
                <Statistic
                  title="数据库"
                  value="已连接"
                  prefix={<CheckCircleOutlined />}
                  valueStyle={{ color: "#52c41a" }}
                />
              </Col>
              <Col span={8}>
                <Statistic
                  title="版本"
                  value="v0.1.0"
                  prefix={<CheckCircleOutlined />}
                />
              </Col>
            </Row>
          </Card>
        </Col>
      </Row>
    </div>
  );
}