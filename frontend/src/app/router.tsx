
import { BrowserRouter, Routes, Route } from "react-router";

import AppLayout from "../components/layout/AppLayout";
import DashboardPage from "../pages/DashboardPage";
import PlaceholderPage from "../pages/PlaceholderPage";
import NotFoundPage from "../pages/NotFoundPage";
import CollectorsPage from "../pages/CollectorsPage";
import AlertsPage from "../pages/AlertsPage";
import AlertDetailPage from "../pages/AlertDetailPage";
import ModelsPage from "../pages/ModelsPage";
import ModelDetailPage from "../pages/ModelDetailPage";
import TrainingPage from "../pages/TrainingPage";
import TrainingDetailPage from "../pages/TrainingDetailPage";
import StatisticsPage from "../pages/StatisticsPage";

export default function AppRouter() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppLayout />}>
          <Route index element={<DashboardPage />} />

          <Route path="monitoring" element={<PlaceholderPage title="Surveillance réseau" />} />
          <Route path="alerts" element={<AlertsPage />} />
          <Route path="alerts/:alertId" element={<AlertDetailPage />} />
          <Route path="collectors" element={<CollectorsPage />} />
          <Route path="models" element={<ModelsPage />} />
          <Route path="models/:modelId" element={<ModelDetailPage />} />
          <Route path="training" element={<TrainingPage />} />
          <Route path="training/:runId" element={<TrainingDetailPage />} />
          <Route path="statistics" element={<StatisticsPage />} />
          <Route path="settings" element={<PlaceholderPage title="Paramètres" />} />

          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
