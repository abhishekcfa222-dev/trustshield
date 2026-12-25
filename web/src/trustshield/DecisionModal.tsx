import { useEffect, useRef, useState } from "react";
import { api, fmtINR } from "../shared/api";
import { ErrorLine } from "../shared/ui";

const ICON: Record<string, string> = { PASS: "✓", WARN: "!", HOLD: "⏸" };
const COOL_OFF = 30;
const RING_R = 26;
const RING_C = 2 * Math.PI * RING_R;

export default function DecisionModal({ result, onClose }: { result: any; onClose: () => void }) {
  const [decision, setDecision] = useState<string>(result.final_decision);
  const [iv, setIv] = useState<any>(result.intervention);
  const [answers, setAnswers] = useState<Record<string, "yes" | "no">>({});
  const [left, setLeft] = useState(COOL_OFF);
  const [status, setStatus] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const confirmedRef = useRef<string | null>(null);

  useEffect(() => {
    if (decision !== "WARN") return;
    const t = setInterval(() => setLeft((x) => Math.max(0, x - 1)), 1000);
    return () => clearInterval(t);
  }, [decision]);

  useEffect(() => {
    if (result.final_decision !== "PASS") return;
    if (confirmedRef.current === result.payment_id) return;
    confirmedRef.current = result.payment_id;
    setBusy(true);
    setErr(null);
    api(`/api/ts/payments/${result.payment_id}/action`, { json: { action: "confirm" } })
      .then(() => setStatus("completed"))
      .catch((e: any) => {
        confirmedRef.current = null;
        setErr(e?.message || "Failed to confirm payment.");
      })
      .finally(() => setBusy(false));
  }, [result.final_decision, result.payment_id]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      if (status || (decision !== "WARN" && decision !== "HOLD")) {
        onClose();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [decision, status, onClose]);

  const qs = iv.safety_questions ?? [];
  const allAnswered = qs.every((q: any) => answers[q.id]);
  const progress = Math.max(0, Math.min(1, left / COOL_OFF));
  const dashOffset = RING_C * (1 - progress);

  const proceed = async () => {
    setBusy(true);
    setErr(null);
    try {
      const r = await api(`/api/ts/assessments/${result.assessment_id}/answers`, { json: { answers } });
      if (r.final_decision === "HOLD") {
        setDecision("HOLD");
        if (r.intervention) setIv(r.intervention);
        return;
      }
      await api(`/api/ts/payments/${result.payment_id}/action`, { json: { action: "confirm" } });
      setStatus("completed");
    } catch (e: any) {
      setErr(e?.message || "Could not complete payment.");
    } finally {
      setBusy(false);
    }
  };

  const cancel = async () => {
    setBusy(true);
    setErr(null);
    try {
      await api(`/api/ts/payments/${result.payment_id}/action`, { json: { action: "cancel" } });
      setStatus("cancelled");
    } catch (e: any) {
      setErr(e?.message || "Could not cancel payment.");
    } finally {
      setBusy(false);
    }
  };

  if (status) {
    return (
      <div className="overlay" onClick={onClose}>
        <div
          className="modal"
          role="dialog"
          aria-modal="true"
          aria-label={status === "completed" ? "Payment completed" : "Payment cancelled"}
          onClick={(e) => e.stopPropagation()}
        >
          <div className={`head ${status === "completed" ? "PASS" : "WARN"}`}>
            <div className={`icon-circle ${status === "completed" ? "PASS" : "WARN"}`}>{status === "completed" ? "✓" : "✕"}</div>
            <div>
              <h2 style={{ margin: 0 }}>{status === "completed" ? `${fmtINR(result.amount)} sent` : "Payment cancelled"}</h2>
              <small>{status === "completed" ? `to ${result.beneficiary.display_name}` : "Your money stays in your account."}</small>
            </div>
          </div>
          <div className="foot"><button className="primary" onClick={onClose}>Done</button></div>
        </div>
      </div>
    );
  }

  return (
    <div className="overlay">
      <div className="modal" role="dialog" aria-modal="true" aria-label={iv.headline}>
        <div className={`head ${decision}`}>
          <div className={`icon-circle ${decision}`}>{ICON[decision]}</div>
          <div>
            <h2 style={{ margin: 0 }}>{iv.headline}</h2>
            <small>{fmtINR(result.amount)} to {result.beneficiary.display_name}</small>
          </div>
        </div>
        <div className="content">
          {err && <ErrorLine error={err} />}
          {iv.customer_message && <p style={{ margin: 0, fontSize: 15 }}>{iv.customer_message}</p>}
          {iv.why_points?.length > 0 && (
            <div>
              <h4>Why we're concerned</h4>
              <ul style={{ margin: 0, paddingLeft: 18 }}>{iv.why_points.map((w: string, i: number) => <li key={i}>{w}</li>)}</ul>
            </div>
          )}
          {decision === "WARN" && (
            <div className="row" style={{ gap: 14, alignItems: "center", padding: "8px 12px", borderRadius: 12, background: "var(--surface-2)" }}>
              <svg width="64" height="64" viewBox="0 0 64 64" aria-label={`Cool-off timer: ${left} seconds remaining`}>
                <circle cx="32" cy="32" r={RING_R} fill="none" stroke="var(--border)" strokeWidth="5" />
                <circle
                  cx="32"
                  cy="32"
                  r={RING_R}
                  fill="none"
                  stroke={left > 0 ? "var(--warn)" : "var(--pass)"}
                  strokeWidth="5"
                  strokeLinecap="round"
                  strokeDasharray={RING_C}
                  strokeDashoffset={dashOffset}
                  transform="rotate(-90 32 32)"
                  style={{ transition: "stroke-dashoffset 1s linear, stroke 0.3s ease" }}
                />
                <text x="32" y="36" textAnchor="middle" fontSize="14" fontWeight="600" fill="var(--fg)">
                  {left}s
                </text>
              </svg>
              <div className="col" style={{ gap: 2 }}>
                <b>{left > 0 ? "Cool-off pause active" : "Cool-off complete"}</b>
                <small className="muted">
                  {left > 0 ? `Take a moment to verify before continuing (${left}s remaining).` : "You may continue once all safety checks are answered."}
                </small>
              </div>
            </div>
          )}
          {decision === "WARN" && qs.length > 0 && (
            <div className="col">
              <h4>Quick safety check</h4>
              {qs.map((q: any) => (
                <div key={q.id} className="q">
                  <span>{q.text}</span>
                  <span className="seg">
                    {(["yes", "no"] as const).map((v) => (
                      <button
                        key={v}
                        aria-pressed={answers[q.id] === v}
                        className={answers[q.id] === v ? "on" : ""}
                        disabled={busy}
                        onClick={() => setAnswers({ ...answers, [q.id]: v })}
                      >
                        {v}
                      </button>
                    ))}
                  </span>
                </div>
              ))}
            </div>
          )}
          {decision === "HOLD" && (
            <div className="card flat" style={{ background: "var(--surface-2)" }}>
              📞 Call TrustBank on <b>1800-000-0000</b> (the number on your card). Never call a number given in a message.
              <br /><small>Case opened for a fraud analyst · review within 24 h</small>
            </div>
          )}
        </div>
        <div className="foot">
          {decision === "WARN" && (
            <>
              <button onClick={proceed} disabled={busy || left > 0 || !allAnswered}>
                {busy ? "Processing…" : left > 0 ? `I understand, continue (${left}s)` : "I understand, continue"}
              </button>
              <button className="primary" disabled={busy} onClick={cancel}>Cancel payment</button>
            </>
          )}
          {decision === "HOLD" && <button className="primary" disabled={busy} onClick={onClose}>OK</button>}
          {decision === "PASS" && err && <button className="primary" onClick={onClose}>Close</button>}
        </div>
      </div>
    </div>
  );
}

