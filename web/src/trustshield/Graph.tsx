import cytoscape from "cytoscape";
import { useEffect, useRef, useState } from "react";

const TYPE_COLOR: Record<string, string> = {
  payment: "#3b5bdb", account: "#e8890c", phone: "#1c7ed6", url_domain: "#d6336c", upi: "#0ca678",
  campaign: "#7048e8", victim: "#868e96",
};

export const GRAPH_LEGEND = TYPE_COLOR;

function isDarkTheme(): boolean {
  const attr = document.documentElement.getAttribute("data-theme");
  if (attr === "dark") return true;
  if (attr === "light") return false;
  return window.matchMedia("(prefers-color-scheme: dark)").matches;
}

export default function Graph({ data }: { data: { nodes: any[]; edges: any[] } | null }) {
  const ref = useRef<HTMLDivElement>(null);
  const [dark, setDark] = useState<boolean>(isDarkTheme);

  useEffect(() => {
    const mq = window.matchMedia("(prefers-color-scheme: dark)");
    const update = () => setDark(isDarkTheme());
    mq.addEventListener("change", update);
    const obs = new MutationObserver(update);
    obs.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    return () => {
      mq.removeEventListener("change", update);
      obs.disconnect();
    };
  }, []);

  useEffect(() => {
    if (!ref.current || !data || data.nodes.length === 0) return;
    const cy = cytoscape({
      container: ref.current,
      elements: [
        ...data.nodes.map((n) => ({ data: { ...n } })),
        ...data.edges.map((e) => ({ data: { ...e } })),
      ],
      style: [
        { selector: "node", style: {
          "background-color": (n: any) => TYPE_COLOR[n.data("type")] ?? "#999",
          label: "data(label)", "font-size": 9, "text-wrap": "wrap", "text-max-width": "110px",
          color: dark ? "#e8eaf1" : "#171a23", "text-valign": "bottom", "text-margin-y": 4,
          width: (n: any) => (n.data("type") === "campaign" ? 34 : n.data("type") === "payment" ? 30 : 18),
          height: (n: any) => (n.data("type") === "campaign" ? 34 : n.data("type") === "payment" ? 30 : 18),
          "border-width": (n: any) => (n.data("flagged") ? 3 : 0), "border-color": "#d6336c",
        } as any },
        { selector: "edge", style: { width: 1.2, "line-color": dark ? "#4a5068" : "#c3c8d4", "curve-style": "bezier",
          "target-arrow-shape": "triangle", "target-arrow-color": dark ? "#4a5068" : "#c3c8d4", "arrow-scale": 0.7 } },
      ],
      layout: { name: "cose", animate: false, nodeRepulsion: () => 9000, idealEdgeLength: () => 70 } as any,
      wheelSensitivity: 0.2,
    });
    return () => cy.destroy();
  }, [data, dark]);

  if (!data || data.nodes.length === 0) {
    return <div className="empty">No network graph data available.</div>;
  }

  return (
    <div>
      <div ref={ref} className="graph" />
      <div className="legend" style={{ marginTop: 6 }}>
        {Object.entries(TYPE_COLOR).map(([k, c]) => <span key={k} style={{ ["--c" as any]: c }}>{k.replace("_", " ")}</span>)}
        <span style={{ ["--c" as any]: "transparent", outline: "none" }}>red ring = on watchlist</span>
      </div>
    </div>
  );
}

