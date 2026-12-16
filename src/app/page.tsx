"use client";

import React, { useMemo, useState } from "react";
import {
  ComplianceReportData,
  SAMPLE_REPORT,
  computeDaysUntilDeadline,
} from "@/lib/pp33";

export default function DashboardPage() {
  const [report, setReport] = useState<ComplianceReportData>(SAMPLE_REPORT);
  const [jurisdictionFilter, setJurisdictionFilter] = useState<string>("ALL");
  const [onlyCrossBorder, setOnlyCrossBorder] = useState<boolean>(false);
  const [jsonInput, setJsonInput] = useState<string>("");
  const [loadError, setLoadError] = useState<string>("");

  const jurisdictions = useMemo(() => {
    const set = new Set<string>(
      report.processor_summary.map((p) => p.jurisdiction)
    );
    return ["ALL", ...Array.from(set)];
  }, [report]);

  const filteredProcessors = useMemo(() => {
    return report.processor_summary.filter((proc) => {
      if (onlyCrossBorder && !proc.is_cross_border) return false;
      if (jurisdictionFilter !== "ALL" && proc.jurisdiction !== jurisdictionFilter) {
        return false;
      }
      return true;
    });
  }, [report, jurisdictionFilter, onlyCrossBorder]);

  const daysLeft = computeDaysUntilDeadline(report.reference_date);

  function handleLoadReportJson() {
    setLoadError("");
    try {
      const parsed = JSON.parse(jsonInput) as ComplianceReportData;
      if (!Array.isArray(parsed.processor_summary) || !Array.isArray(parsed.obligations)) {
        setLoadError("Invalid JSON: expected output from `python -m pp33_mapper scan --format json`.");
        return;
      }
      setReport(parsed);
      setJurisdictionFilter("ALL");
    } catch {
      setLoadError("Could not parse JSON. Paste valid output from the Python CLI scanner.");
    }
  }

  return (
    <>
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>

      <header className="header">
        <div className="header-inner">
          <div>
            <p className="eyebrow">Indonesia UU PDP / PP 33/2026 Readiness</p>
            <h1>Cross-Border Data &amp; AI Processor Mapper</h1>
            <p className="subtitle">
              Map third-party LLM/API endpoints leaving Indonesia, inspect personal data
              signals, and track all 8 PP 33/2026 compliance obligations.
            </p>
          </div>
          <div className="deadline-pill" aria-label="Enforcement deadline countdown">
            <span className="muted">Enforcement Deadline: {report.enforcement_deadline}</span>
            <strong>{daysLeft >= 0 ? `${daysLeft} days remaining` : `${Math.abs(daysLeft)} days elapsed`}</strong>
          </div>
        </div>
      </header>

      <main id="main-content" tabIndex={-1} className="container">
        <section aria-labelledby="summary-heading">
          <h2 id="summary-heading">Scan &amp; Readiness Summary</h2>
          <div className="metrics-grid">
            <div className="card">
              <p className="metric-label">PP 33/2026 Readiness Score</p>
              <p className="metric-value">{report.readiness_score} / 100</p>
              <span className={`badge badge-${report.overall_status === "compliant" ? "pass" : report.overall_status === "action_required" ? "warning" : "fail"}`}>
                {report.overall_status.replace("_", " ")}
              </span>
            </div>
            <div className="card">
              <p className="metric-label">Cross-Border Processors</p>
              <p className="metric-value">
                {report.scan.cross_border_processors.length} / {report.processor_summary.length}
              </p>
              <span className="muted">
                Jurisdictions: {report.scan.jurisdictions.join(", ") || "None"}
              </span>
            </div>
            <div className="card">
              <p className="metric-label">Detected PII Signals</p>
              <p className="metric-value">{report.scan.pii_signals_in_codebase.length}</p>
              <span className="muted">
                {report.scan.pii_signals_in_codebase.join(", ") || "No direct PII fields"}
              </span>
            </div>
            <div className="card">
              <p className="metric-label">PII Redaction Middleware</p>
              <p className="metric-value">
                {report.scan.redaction_mechanisms_found ? "Detected" : "Missing"}
              </p>
              <span className="muted">Target: {report.scan.target_path}</span>
            </div>
          </div>
        </section>

        <section aria-labelledby="processors-heading">
          <h2 id="processors-heading">Third-Party LLM &amp; API Processor Map</h2>
          <div className="controls-bar">
            <div className="field-group">
              <label htmlFor="jurisdiction-select">Filter by Jurisdiction</label>
              <select
                id="jurisdiction-select"
                value={jurisdictionFilter}
                onChange={(e) => setJurisdictionFilter(e.target.value)}
              >
                {jurisdictions.map((j) => (
                  <option key={j} value={j}>
                    {j}
                  </option>
                ))}
              </select>
            </div>
            <div className="field-group">
              <label htmlFor="crossborder-toggle">Transfer Scope</label>
              <button
                id="crossborder-toggle"
                type="button"
                className="btn"
                aria-pressed={onlyCrossBorder}
                onClick={() => setOnlyCrossBorder((prev) => !prev)}
              >
                {onlyCrossBorder ? "Showing Cross-Border Only" : "Show Cross-Border Only"}
              </button>
            </div>
          </div>

          <div
            tabIndex={0}
            role="region"
            aria-labelledby="processor-table-caption"
            className="table-wrapper"
          >
            <table className="processor-table">
              <caption id="processor-table-caption">
                Detected External Endpoints &amp; Transfer Safeguards ({filteredProcessors.length})
              </caption>
              <thead>
                <tr>
                  <th scope="col">Processor</th>
                  <th scope="col">Jurisdiction</th>
                  <th scope="col">Transfer</th>
                  <th scope="col">Risk</th>
                  <th scope="col">Transfer Basis</th>
                  <th scope="col">DPA</th>
                  <th scope="col">Files</th>
                </tr>
              </thead>
              <tbody>
                {filteredProcessors.map((proc) => (
                  <tr key={proc.provider_id}>
                    <th scope="row">
                      {proc.provider_name}
                      <div className="muted">{proc.recommended_alternative}</div>
                    </th>
                    <td>{proc.jurisdiction}</td>
                    <td>{proc.is_cross_border ? "Cross-Border" : "Domestic (ID)"}</td>
                    <td>
                      <span className={`badge badge-${proc.highest_risk}`}>
                        {proc.highest_risk}
                      </span>
                    </td>
                    <td>{proc.transfer_basis}</td>
                    <td>{proc.dpa_signed ? "Signed" : "Missing"}</td>
                    <td>{proc.files.join(", ")}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section aria-labelledby="obligations-heading" style={{ marginBlockStart: "2rem" }}>
          <h2 id="obligations-heading">8-Point PP 33/2026 Compliance Obligations</h2>
          <div className="obligations-grid">
            {report.obligations.map((ob) => (
              <article key={ob.code} className="card obligation-card">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "0.5rem" }}>
                  <span className={`badge badge-${ob.status}`}>{ob.status}</span>
                  <span className="muted">
                    {ob.score} / {ob.max_score} pts
                  </span>
                </div>
                <h3>
                  {ob.number}. {ob.title_id}
                </h3>
                <p className="muted" style={{ margin: "0 0 0.5rem" }}>
                  {ob.title_en}
                </p>
                <p style={{ margin: "0 0 0.5rem", fontSize: "0.9375rem" }}>{ob.summary}</p>
                <p className="muted" style={{ margin: 0 }}>
                  <strong>Action:</strong> {ob.remediation}
                </p>
              </article>
            ))}
          </div>
        </section>

        <section aria-labelledby="loader-heading" className="card json-loader">
          <h2 id="loader-heading" style={{ marginTop: 0 }}>
            Import Python CLI Report JSON
          </h2>
          <div className="field-group">
            <label htmlFor="report-json-input">
              Paste output from <code>python -m pp33_mapper scan &lt;path&gt; --format json</code>
            </label>
            <textarea
              id="report-json-input"
              value={jsonInput}
              onChange={(e) => setJsonInput(e.target.value)}
              aria-describedby="report-json-help"
              placeholder='{"reference_date": "2026-12-17", ...}'
            />
          </div>
          <p id="report-json-help" className="muted">
            Client-side only — your scan report stays in your browser.
          </p>
          <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap" }}>
            <button type="button" className="btn btn-primary" onClick={handleLoadReportJson}>
              Load Scan Report
            </button>
            <button
              type="button"
              className="btn"
              onClick={() => {
                setReport(SAMPLE_REPORT);
                setJsonInput("");
                setLoadError("");
              }}
            >
              Reset to Sample Report
            </button>
          </div>
          {loadError ? (
            <p role="alert" className="error-text">
              {loadError}
            </p>
          ) : null}
        </section>
      </main>
    </>
  );
}
