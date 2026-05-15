import { ReactNode, useMemo, useState } from "react";
import { NavLink, useLocation, useNavigate } from "react-router-dom";

import { useAuth } from "../context/AuthContext";
import { PageToolbarAction, PageToolbarProvider } from "../context/PageToolbarContext";

const links = [
  { to: "/", label: "Dashboard" },
  { to: "/users", label: "Users" },
  { to: "/vehicles", label: "Vehicles" },
  { to: "/drivers", label: "Drivers" },
  { to: "/geofences", label: "Geofences" },
  { to: "/tasks", label: "Tasks" },
  { to: "/vehicle-requests", label: "Requests" },
  { to: "/trips", label: "Trips" },
  { to: "/reports", label: "Reports" }
];

export function Layout({ children }: { children: ReactNode }) {
  const { logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [primaryAction, setPrimaryAction] = useState<PageToolbarAction | null>(null);

  const pageTitles: Record<string, string> = {
    "/": "Dashboard",
    "/users": "Users",
    "/vehicles": "Vehicles",
    "/drivers": "Drivers",
    "/geofences": "Geofences",
    "/tasks": "Tasks",
    "/vehicle-requests": "Vehicle Requests",
    "/trips": "Trips",
    "/reports": "Reports",
  };

  const title = location.pathname.startsWith("/trips/") ? "Trip Detail" : (pageTitles[location.pathname] ?? "Vehicle Management");
  const toolbarContextValue = useMemo(() => ({ setPrimaryAction }), []);

  return (
    <PageToolbarProvider value={toolbarContextValue}>
      <div className="shell">
        <aside className="sidebar">
          <div className="sidebar-top">
            <p className="eyebrow">Fleet Control</p>
            <h1>Vehicle Management</h1>
          </div>
          <div className="sidebar-nav-wrap">
            <nav className="sidebar-nav">
              {links.map((link) => (
                <NavLink key={link.to} to={link.to} className="nav-link">
                  {link.label}
                </NavLink>
              ))}
            </nav>
          </div>
          <button className="ghost-button" onClick={logout}>
            Sign out
          </button>
        </aside>
        <main className="content">
          <div className="page-toolbar">
            <div className="page-toolbar-actions">
              <button className="ghost-button back-button" onClick={() => navigate(-1)}>
                Back
              </button>
              {primaryAction ? (
                <button type="button" onClick={primaryAction.onClick}>
                  {primaryAction.label}
                </button>
              ) : null}
            </div>
            <div className="page-toolbar-copy">
              <h2>{title}</h2>
            </div>
          </div>
          {children}
        </main>
      </div>
    </PageToolbarProvider>
  );
}
