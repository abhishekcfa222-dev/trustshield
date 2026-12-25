import { Suspense, lazy, useEffect, useState } from "react";
import { NavLink, Route, Routes, useLocation } from "react-router-dom";
import { firebaseEnabled, onUser, signIn, signOut } from "./shared/auth";
import { Badge, Skeleton, useHealth } from "./shared/ui";

const PayPage = lazy(() => import("./trustshield/PayPage"));
const AnalystPage = lazy(() => import("./trustshield/AnalystPage"));
const IntelPage = lazy(() => import("./trustshield/IntelPage"));
const InsightsPage = lazy(() => import("./trustshield/InsightsPage"));

type Theme = "system" | "light" | "dark";

function readInitialTheme(): Theme {
  try {
    const saved = localStorage.getItem("ts-theme");
    if (saved === "light" || saved === "dark" || saved === "system") return saved;
  } catch {
    /* ignore storage errors */
  }
  return "system";
}

export default function App() {
  const health = useHealth();
  const location = useLocation();
  const [user, setUser] = useState<string | null>(null);
  const [theme, setTheme] = useState<Theme>(readInitialTheme);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem("ts-theme", theme);
    } catch {
      /* ignore storage errors */
    }
  }, [theme]);

  useEffect(() => {
    if (!firebaseEnabled) return;
    let off: (() => void) | undefined;
    onUser((u) => setUser(u?.email ?? null)).then((f) => (off = f));
    return () => off?.();
  }, []);

  const live = health?.config?.gemini_backend && health.config.gemini_backend !== "mock";
  const isPayActive = location.pathname === "/" || location.pathname === "/ts/pay";

  if (firebaseEnabled && !user) {
    return (
      <div className="page" style={{ maxWidth: 480, paddingTop: 80 }}>
        <div className="card col" style={{ alignItems: "center", gap: 14 }}>
          <h1>TrustShield</h1>
          <p className="muted">Sign in to open the demo.</p>
          <button className="primary" onClick={() => signIn()}>Sign in with Google</button>
        </div>
      </div>
    );
  }

  return (
    <>
      <header className="topbar">
        <NavLink to="/ts/pay" className="logo"><span className="mark">◆</span> TrustShield</NavLink>
        <nav className="nav" aria-label="Primary">
          <div className="nav-group" role="group" aria-label="Customer">
            <NavLink to="/ts/pay" className={isPayActive ? "active" : undefined}>New payment</NavLink>
          </div>
          <span className="sep" aria-hidden="true" />
          <div className="nav-group" role="group" aria-label="Internal">
            <NavLink to="/ts/analyst">Analyst</NavLink>
            <NavLink to="/ts/intel">Scam intel</NavLink>
            <NavLink to="/ts/insights">Insights</NavLink>
          </div>
        </nav>
        <span className="spacer" />
        <div className="topbar-meta row">
          <span className="synthetic">SYNTHETIC DATA</span>
          {health && (
            <Badge tone={live ? "ok" : "warning"}>
              {live ? `Gemini · ${health.config.fast_model}` : "Offline mock (no Gemini)"}
            </Badge>
          )}
          <div className="theme-seg" role="group" aria-label="Color theme">
            {(["system", "light", "dark"] as Theme[]).map((t) => (
              <button
                key={t}
                type="button"
                className={theme === t ? "on" : undefined}
                onClick={() => setTheme(t)}
                aria-pressed={theme === t}
                title={`Theme: ${t}`}
              >
                {t === "system" ? "System" : t === "light" ? "Light" : "Dark"}
              </button>
            ))}
          </div>
          {firebaseEnabled && user && <button className="small ghost" onClick={() => signOut()}>{user} · Sign out</button>}
        </div>
      </header>
      <main className="page-enter" key={location.pathname}>
        <Suspense
          fallback={
            <div className="page col" style={{ gap: 12 }}>
              <Skeleton height={28} width="40%" />
              <Skeleton height={20} />
              <Skeleton height={20} />
              <Skeleton height={20} width="85%" />
              <Skeleton height={20} />
              <Skeleton height={20} width="70%" />
            </div>
          }
        >
          <Routes>
            <Route path="/" element={<PayPage />} />
            <Route path="/ts/pay" element={<PayPage />} />
            <Route path="/ts/analyst" element={<AnalystPage />} />
            <Route path="/ts/analyst/:caseId" element={<AnalystPage />} />
            <Route path="/ts/intel" element={<IntelPage />} />
            <Route path="/ts/insights" element={<InsightsPage />} />
          </Routes>
        </Suspense>
      </main>
    </>
  );
}
