import { Layout, Menu, Typography } from "antd";
import type { MenuProps } from "antd";
import { Link, Route, Routes, useLocation } from "react-router-dom";

import { HomePage } from "../pages/HomePage";
import { SearchPage } from "../pages/SearchPage";

const menuItems: MenuProps["items"] = [
  {
    key: "/",
    label: <Link to="/">Главная</Link>
  },
  {
    key: "/search",
    label: <Link to="/search">Поиск</Link>
  }
];

export function App() {
  const location = useLocation();
  const selectedKey = location.pathname === "/search" ? "/search" : "/";

  return (
    <Layout className="app-shell">
      <Layout.Header className="app-header">
        <Typography.Title level={1} className="app-title">
          norma-search
        </Typography.Title>
        <Menu
          theme="dark"
          mode="horizontal"
          selectedKeys={[selectedKey]}
          items={menuItems}
          className="app-menu"
        />
      </Layout.Header>
      <Layout.Content className="app-content">
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/search" element={<SearchPage />} />
        </Routes>
      </Layout.Content>
    </Layout>
  );
}
