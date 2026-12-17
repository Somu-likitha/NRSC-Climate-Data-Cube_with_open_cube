
import { useState, useEffect } from "react";
import axios from "axios";
import {
  LayoutDashboard,
  Upload,
  Map,
  ChartNoAxesCombined,
  Globe,
  Menu,
  Bell,
  Database,
  Activity,
  Layers,
  CheckCircle2,
  Clock,
  ArrowUpRight,
} from "lucide-react";
import UploadData from "./pages/UploadData";
import MapExplorer from "./pages/MapExplorer";
import Visualizations from "./pages/Visualizations";
import "./App.css";

function App() {
  const [activePage, setActivePage] = useState("Dashboard");

  const [health, setHealth] = useState(null);
const [backendError, setBackendError] = useState("");

useEffect(() => {
  const fetchHealth = async () => {
    try {
      const response = await axios.get(
        "http://127.0.0.1:8000/api/health"
      );

      setHealth(response.data);
      setBackendError("");
    } catch (error) {
      console.error("Backend connection failed:", error);
      setBackendError("Backend disconnected");
    }
  };

  fetchHealth();

  const interval = setInterval(fetchHealth, 30000);

  return () => clearInterval(interval);
}, []);
  const navigation = [
    { name: "Dashboard", icon: LayoutDashboard },
    { name: "Upload Data", icon: Upload },
    { name: "Map Explorer", icon: Map },
    { name: "Visualizations", icon: ChartNoAxesCombined },
  ];

  return (
    <div className="app-container">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">
            <Globe size={27} />
          </div>
          <div>
            <h2>CLIMATE CUBE</h2>
            <span>NRSC · NICES</span>
          </div>
        </div>

        <div className="nav-label">WORKSPACE</div>

        <nav className="navigation">
          {navigation.map((item) => {
            const Icon = item.icon;
            return (
              <button
                key={item.name}
                className={`nav-item ${
                  activePage === item.name ? "active" : ""
                }`}
                onClick={() => setActivePage(item.name)}
              >
                <Icon size={19} />
                <span>{item.name}</span>
              </button>
            );
          })}
        </nav>

        <div className="sidebar-bottom">
          <div className="system-status">
            <span
              className="status-dot"
              style={{
                background: health ? "#36c98f" : backendError ? "#e45b5b" : "#e4ad48"
              }}
            ></span>
            <div>
              <strong>Cube System</strong>
              <small>
                {health
                  ? "Backend connected"
                  : backendError || "Connecting..."}
              </small>
            </div>
          </div>
          <p>SCATSAT Ocean Wind Data</p>
          <p>Version 1.0.0</p>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div>
            <span className="breadcrumb">NRSC / Climate Data Cube</span>
            <h1>{activePage}</h1>
          </div>

          <div className="topbar-actions">
            <button className="icon-button" aria-label="Notifications">
              <Bell size={19} />
            </button>
            <div className="user-avatar">N</div>
          </div>
        </header>

        {activePage === "Dashboard" ? (
          <section className="dashboard">
            <div className="welcome-section">
              <div>
                <span className="eyebrow">EARTH OBSERVATION DATA PLATFORM</span>
                <h2>Explore the Earth's Ocean Wind Data</h2>
                <p>
                  Ingest, manage, explore and analyze daily SCATSAT
                  ocean wind observations through an integrated data cube.
                </p>
              </div>
              <div className="welcome-globe">
                <Globe size={105} strokeWidth={0.8} />
              </div>
            </div>

            <div className="section-heading">
              <div>
                <h2>Cube Overview</h2>
                <p>Summary of the indexed SCATSAT dataset</p>
              </div>
            </div>

            <div className="stats-grid">
              <div className="stat-card">
                <div className="stat-top">
                  <span>Total Datasets</span>
                  <Database size={20} />
                </div>
                <h3> {health ? health.active_dataset_count : "--"}</h3>
                <small>Indexed daily datasets</small>
              </div>

              <div className="stat-card">
                <div className="stat-top">
                  <span>Measurements</span>
                  <Activity size={20} />
                </div>
                <h3>7</h3>
                <small>Available data variables</small>
              </div>

              <div className="stat-card">
                <div className="stat-top">
                  <span>Grid Resolution</span>
                  <Layers size={20} />
                </div>
                <h3>0.25°</h3>
                <small>Global spatial grid</small>
              </div>

              <div className="stat-card">
                <div className="stat-top">
                  <span>Cube Status</span>
                  <CheckCircle2 size={20} />
                </div>
                <h3 className="status-text">
                    {health
                      ? health.odc_connection === "connected"
                        ? "Connected"
                        : "Disconnected"
                      : backendError || "Checking..."}
                </h3>
                <small>Open Data Cube connection</small>
              </div>
            </div>

            <div className="section-heading">
              <div>
                <h2>Platform Modules</h2>
                <p>Select a module to continue</p>
              </div>
            </div>

            <div className="modules-grid">
              {[
                {
                  name: "Upload Data",
                  description: "Upload and ingest daily NetCDF datasets.",
                  icon: Upload,
                },
                {
                  name: "Map Explorer",
                  description: "Explore ocean wind measurements geographically.",
                  icon: Map,
                },
                {
                  name: "Visualizations",
                  description: "Analyze temporal trends and data statistics.",
                  icon: ChartNoAxesCombined,
                },
              ].map((module) => {
                const Icon = module.icon;
                return (
                  <button
                    className="module-card"
                    key={module.name}
                    onClick={() => setActivePage(module.name)}
                  >
                    <div className="module-icon">
                      <Icon size={23} />
                    </div>
                    <h3>{module.name}</h3>
                    <p>{module.description}</p>
                    <span className="module-link">
                      Open module <ArrowUpRight size={16} />
                    </span>
                  </button>
                );
              })}
            </div>

            <div className="recent-section">
              <div>
                <h2>Dataset Information</h2>
                <p>Current data product</p>
              </div>
              <div className="dataset-info">
                <div>
                  <span>Product</span>
                  <strong>SCATSAT Ocean Wind – 25 km Daily</strong>
                </div>
                <div>
                  <span>Data Source</span>
                  <strong>NRSC · NICES</strong>
                </div>
                <div>
                  <span>Measurements</span>
                  <strong>7 wind parameters</strong>
                </div>
              </div>
            </div>
          </section>
            ) : activePage === "Upload Data" ? (
          <UploadData />
          ) : activePage === "Map Explorer" ? (
          <MapExplorer />
          ) : activePage === "Visualizations" ? (
          <Visualizations />
        ) : (
          <section className="placeholder-page">
            <div className="placeholder-icon">
              {(() => {
                const selected = navigation.find(
                  (item) => item.name === activePage
                );
                const Icon = selected?.icon || Clock;
                return <Icon size={42} />;
              })()}
            </div>
            <h2>{activePage}</h2>
            <p>
              This module will be implemented and connected to the
              FastAPI backend in the next development steps.
            </p>
          </section>
        )}

        <footer className="footer">
          <span>NRSC · NICES Climate Data Cube</span>
          <span>SCATSAT Ocean Wind Product</span>
        </footer>
      </main>
    </div>
  );
}

export default App;
