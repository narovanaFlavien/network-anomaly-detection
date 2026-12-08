
import { BrowserRouter, Routes, Route } from "react-router";

import AppLayout from "../components/layout/AppLayout";
import DashboardPage from "../pages/DashboardPage";
import PlaceholderPage from "../pages/PlaceholderPage";
import NotFoundPage from "../pages/NotFoundPage";
import CollectorsPage from "../pages/CollectorsPage";

export default function AppRouter() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppLayout />}>
          <Route index element={<DashboardPage />} />

          <Route path="monitoring" element={<PlaceholderPage title="Surveillance réseau" />} />
          <Route path="alerts" element={<PlaceholderPage title="Alertes" />} />
          <Route path="collectors" element={<CollectorsPage />} />
          <Route path="models" element={<PlaceholderPage title="Modèles IA" />} />
          <Route path="training" element={<PlaceholderPage title="Apprentissage" />} />
          <Route path="statistics" element={<PlaceholderPage title="Statistiques" />} />
          <Route path="settings" element={<PlaceholderPage title="Paramètres" />} />

          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
