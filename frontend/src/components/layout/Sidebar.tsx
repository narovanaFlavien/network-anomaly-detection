
import {
  Activity,
  Bell,
  BrainCircuit,
  ChartBar,
  GraduationCap,
  LayoutDashboard,
  Radio,
  Settings,
} from "lucide-react";

import { NavLink } from "react-router";

interface SidebarProps {
  isOpen: boolean;
  onClose: () => void;
}

const navigation = [
  { label: "Vue générale", path: "/", icon: LayoutDashboard },
  { label: "Surveillance", path: "/monitoring", icon: Activity },
  { label: "Alertes", path: "/alerts", icon: Bell },
  { label: "Collecteurs", path: "/collectors", icon: Radio },
  { label: "Modèles IA", path: "/models", icon: BrainCircuit },
  { label: "Apprentissage", path: "/training", icon: GraduationCap },
  { label: "Statistiques", path: "/statistics", icon: ChartBar },
  { label: "Paramètres", path: "/settings", icon: Settings },
];

export default function Sidebar({ isOpen, onClose }: SidebarProps) {
  return (
    <>
      {isOpen && (
        <button
          aria-label="Fermer le menu"
          onClick={onClose}
          className="fixed inset-0 z-40 bg-black/60 lg:hidden"
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-50 flex w-64 flex-col border-r border-slate-800 bg-slate-950 transition-transform duration-300 lg:translate-x-0 ${
          isOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        {/* Logo */}
        <div className="flex h-16 items-center gap-3 border-b border-slate-800 px-6">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-blue-600">
            <Activity size={21} className="text-white" />
          </div>

          <div>
            <h1 className="text-sm font-bold text-white">NetGuard AI</h1>
            <p className="text-xs text-slate-500">Network Security</p>
          </div>
        </div>

        {/* Navigation */}
        <nav className="flex-1 space-y-1 overflow-y-auto p-4">
          <p className="mb-3 px-3 text-xs font-semibold uppercase tracking-wider text-slate-500">
            Menu principal
          </p>

          {navigation.map(({ label, path, icon: Icon }) => (
            <NavLink
              key={path}
              to={path}
              end={path === "/"}
              onClick={onClose}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm transition-colors ${
                  isActive
                    ? "bg-blue-600/15 font-medium text-blue-400"
                    : "text-slate-400 hover:bg-slate-800 hover:text-white"
                }`
              }
            >
              <Icon size={19} />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        {/* Footer */}
        <div className="border-t border-slate-800 p-4">
          <p className="text-xs text-slate-500">
            Network Anomaly Detection
          </p>
          <p className="mt-1 text-xs text-slate-600">Version 1.0.0</p>
        </div>
      </aside>
    </>
  );
}
