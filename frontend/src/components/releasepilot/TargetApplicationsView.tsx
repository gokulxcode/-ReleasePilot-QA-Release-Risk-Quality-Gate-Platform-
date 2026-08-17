import React, { useState, useEffect } from 'react';
import {
  Globe,
  ShieldCheck,
  ShieldAlert,
  Play,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Clock,
  Sparkles,
  ExternalLink,
  Plus,
  RefreshCw,
  Search,
  FileText,
  Bug,
  Lock,
  Layers,
  ArrowRight,
  Printer,
  ChevronDown,
  ChevronUp,
  Cpu,
  Zap,
  Trash2
} from 'lucide-react';
import { releasePilotApi } from '../../services/api';
import {
  TargetApplication,
  QAScanDetail,
  QAFindingItem,
  DiscoveredTestCaseItem,
  TargetValidationResult
} from '../../types';

export const TargetApplicationsView: React.FC = () => {
  // Target Onboarding State
  const [targetName, setTargetName] = useState('Example Web Application');
  const [targetUrl, setTargetUrl] = useState('https://example.com');
  const [environment, setEnvironment] = useState<'STAGING' | 'PRODUCTION' | 'DEV' | 'QA'>('STAGING');
  const [description, setDescription] = useState('Public application endpoint for automated black-box release verification');
  const [authType, setAuthType] = useState('NONE');

  // Validation State
  const [isValidating, setIsValidating] = useState(false);
  const [validationResult, setValidationResult] = useState<TargetValidationResult | null>(null);

  // Targets List State
  const [targets, setTargets] = useState<TargetApplication[]>([]);
  const [loadingTargets, setLoadingTargets] = useState(false);
  const [selectedTargetId, setSelectedTargetId] = useState<number | null>(null);

  // Scan & Results State
  const [isScanning, setIsScanning] = useState(false);
  const [scanProgressStage, setScanProgressStage] = useState(0);
  const [scanProgressPct, setScanProgressPct] = useState(0);
  const [currentScanDetail, setCurrentScanDetail] = useState<QAScanDetail | null>(null);
  const [activeCategoryFilter, setActiveCategoryFilter] = useState<string>('ALL');
  const [defectCreationMap, setDefectCreationMap] = useState<{ [findingId: number]: string }>({});

  // Report Export Modal
  const [showReportModal, setShowReportModal] = useState(false);

  const SCAN_STAGES = [
    { name: "URL & SSRF Policy Validation", desc: "Verifying protocol, DNS resolution, and IP range safety" },
    { name: "HTTP Availability & SLA Latency", desc: "Checking status code, TTFB, and redirect chains" },
    { name: "SSL/TLS Handshake & Certificates", desc: "Validating cipher suites and certificate expiration" },
    { name: "Page Load & DOM Inventory", desc: "Parsing HTML headings, forms, inputs, and structure" },
    { name: "Headless Browser Automation", desc: "Executing dynamic Chromium client-side rendering" },
    { name: "JavaScript Console & Error Audit", desc: "Detecting uncaught client exceptions and console logs" },
    { name: "Network & Background API Integrity", desc: "Auditing client-side fetch calls and XHR responses" },
    { name: "Same-Domain Internal Link Validation", desc: "Probing discovered routes for broken 404/5xx links" },
    { name: "Static Resource Verification", desc: "Checking images, CSS stylesheets, and JS bundles" },
    { name: "Security Headers & Basic Accessibility", desc: "Auditing HSTS, CSP, X-Frame-Options, and alt attributes" },
    { name: "Deterministic Risk & Quality Gate Verdict", desc: "Synthesizing empirical findings into release decision" }
  ];

  useEffect(() => {
    loadTargets();
  }, []);

  const loadTargets = async () => {
    setLoadingTargets(true);
    try {
      const res = await releasePilotApi.getTargets();
      setTargets(res.data);
      if (res.data.length > 0 && !selectedTargetId) {
        setSelectedTargetId(res.data[0].id);
        loadTargetScanDetail(res.data[0].id);
      }
    } catch (err) {
      console.error("Failed to load targets", err);
    } finally {
      setLoadingTargets(false);
    }
  };

  const loadTargetScanDetail = async (targetId: number) => {
    try {
      const targetRes = await releasePilotApi.getTarget(targetId);
      if (targetRes.data.recent_scans && targetRes.data.recent_scans.length > 0) {
        const latestScanId = targetRes.data.recent_scans[0].id;
        const resultsRes = await releasePilotApi.getScanResults(latestScanId);
        setCurrentScanDetail(resultsRes.data);
      } else {
        setCurrentScanDetail(null);
      }
    } catch (err) {
      console.error("Failed to load target scans", err);
    }
  };

  const handleValidateUrl = async () => {
    if (!targetUrl.trim()) return;
    setIsValidating(true);
    setValidationResult(null);
    try {
      const res = await releasePilotApi.validateTargetUrl(targetUrl.trim());
      setValidationResult(res.data);
    } catch (err: any) {
      setValidationResult({
        is_valid: false,
        error: err.response?.data?.detail || err.message,
        security_blocked: true
      });
    } finally {
      setIsValidating(false);
    }
  };

  const handleStartScan = async (targetToScanId?: number) => {
    let targetId = targetToScanId;

    // If no target ID provided, create or select target from form
    if (!targetId) {
      if (!targetUrl.trim() || !targetName.trim()) {
        alert("Please provide target name and URL.");
        return;
      }

      try {
        const createRes = await releasePilotApi.createTarget({
          name: targetName.trim(),
          url: targetUrl.trim(),
          environment,
          description,
          auth_type: authType
        });
        targetId = createRes.data.id;
        setSelectedTargetId(targetId);
        await loadTargets();
      } catch (err: any) {
        alert(`Target onboarding failed: ${err.response?.data?.detail || err.message}`);
        return;
      }
    }

    // Start animated scan stages
    setIsScanning(true);
    setScanProgressStage(0);
    setScanProgressPct(5);

    const progressInterval = setInterval(() => {
      setScanProgressStage((prev) => {
        const next = prev < SCAN_STAGES.length - 1 ? prev + 1 : prev;
        setScanProgressPct(Math.round(((next + 1) / SCAN_STAGES.length) * 95));
        return next;
      });
    }, 450);

    try {
      const scanRes = await releasePilotApi.triggerTargetScan(targetId!);
      clearInterval(progressInterval);
      setScanProgressStage(SCAN_STAGES.length - 1);
      setScanProgressPct(100);

      // Load full results
      const resultsRes = await releasePilotApi.getScanResults(scanRes.data.scan_id);
      setCurrentScanDetail(resultsRes.data);
      await loadTargets();
    } catch (err: any) {
      clearInterval(progressInterval);
      alert(`QA Scan failed: ${err.response?.data?.detail || err.message}`);
    } finally {
      setTimeout(() => {
        setIsScanning(false);
      }, 500);
    }
  };

  const handleCreateDefect = async (finding: QAFindingItem) => {
    if (!currentScanDetail) return;
    try {
      const res = await releasePilotApi.createDefectFromFinding(
        currentScanDetail.scan_id,
        finding.id,
        finding.severity,
        'HIGH'
      );
      setDefectCreationMap((prev) => ({
        ...prev,
        [finding.id]: res.data.bug_id
      }));
    } catch (err: any) {
      alert(`Failed to file defect: ${err.response?.data?.detail || err.message}`);
    }
  };

  const handleDeleteTarget = async (id: number, e: React.MouseEvent) => {
    e.stopPropagation();
    if (!confirm("Are you sure you want to remove this target application?")) return;
    try {
      await releasePilotApi.deleteTarget(id);
      if (selectedTargetId === id) {
        setSelectedTargetId(null);
        setCurrentScanDetail(null);
      }
      await loadTargets();
    } catch (err: any) {
      alert(`Delete failed: ${err.message}`);
    }
  };

  const filteredFindings = currentScanDetail?.findings.filter((f) => {
    if (activeCategoryFilter === 'ALL') return true;
    return f.category === activeCategoryFilter;
  }) || [];

  return (
    <div className="space-y-8 animate-fadeIn">
      {/* Header Banner */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 lg:p-8 shadow-2xl relative overflow-hidden">
        <div className="absolute -top-24 -right-24 w-96 h-96 bg-sky-500/10 rounded-full blur-3xl pointer-events-none" />
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6 relative z-10">
          <div>
            <div className="flex items-center gap-3">
              <div className="p-2.5 rounded-xl bg-sky-500/10 border border-sky-500/20 text-sky-400">
                <Globe className="w-6 h-6" />
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <h1 className="text-xl lg:text-2xl font-black tracking-tight text-white">
                    Target Applications & Black-Box QA Scanner
                  </h1>
                  <span className="px-2 py-0.5 rounded text-[10px] font-extrabold bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
                    BLACK-BOX ENGINE
                  </span>
                </div>
                <p className="text-xs text-slate-400 mt-1">
                  Onboard external websites or microservices for automated URL reachability, SSL, performance, DOM inventory, security headers, and deterministic quality-gate scoring.
                </p>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3 flex-wrap">
            <button
              onClick={() => handleStartScan()}
              disabled={isScanning}
              className="flex items-center gap-2 px-4 py-2.5 bg-sky-500 hover:bg-sky-400 text-slate-950 rounded-xl text-xs font-black transition-all shadow-lg shadow-sky-500/25 active:scale-95 disabled:opacity-50"
            >
              {isScanning ? (
                <>
                  <RefreshCw className="w-4 h-4 animate-spin" />
                  <span>Scanning Target...</span>
                </>
              ) : (
                <>
                  <Play className="w-4 h-4 fill-current" />
                  <span>Start QA Scan</span>
                </>
              )}
            </button>

            {currentScanDetail && (
              <button
                onClick={() => setShowReportModal(true)}
                className="flex items-center gap-2 px-3.5 py-2.5 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-xl text-xs font-bold border border-slate-700 transition-all active:scale-95"
              >
                <FileText className="w-4 h-4 text-sky-400" />
                <span>Export QA Report</span>
              </button>
            )}
          </div>
        </div>

        {/* Dual Architecture Explanation Pill */}
        <div className="mt-6 pt-4 border-t border-slate-800/80 flex flex-col md:flex-row items-start md:items-center justify-between gap-4 text-xs text-slate-400">
          <div className="flex items-center gap-2">
            <span className="text-sky-400 font-bold">● Dual QA Paradigm:</span>
            <span>
              <strong>WorkHub</strong> provides deep white-box testing (API, DB, RBAC, Traces, Chaos), while <strong>Target Scanner</strong> provides black-box web evaluation (HTTP, SSL, DOM, Performance, Security Headers).
            </span>
          </div>
          <div className="flex items-center gap-2 text-[11px] text-slate-400 font-mono">
            <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
            <span>SSRF Policy Active (10.0.0.0/8, 127.0.0.0/8, 169.254.0.0/16 Blocked)</span>
          </div>
        </div>
      </div>

      {/* Grid: Onboarding Card (Left) & Recent Targets List (Right) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        
        {/* TARGET APPLICATION ONBOARDING (Left 5 cols) */}
        <div className="lg:col-span-5 bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-xl space-y-5">
          <div className="flex items-center justify-between border-b border-slate-800 pb-3">
            <div className="flex items-center gap-2">
              <Plus className="w-4 h-4 text-sky-400" />
              <h2 className="text-sm font-bold text-white uppercase tracking-wider">
                Target Application Onboarding
              </h2>
            </div>
            <span className="text-[10px] text-slate-400 font-mono">STEP 1 OF 2</span>
          </div>

          <div className="space-y-4">
            <div>
              <label className="text-[11px] font-bold text-slate-300 block mb-1">
                Target Application Name *
              </label>
              <input
                type="text"
                value={targetName}
                onChange={(e) => setTargetName(e.target.value)}
                placeholder="e.g. My eCommerce Web App"
                className="w-full px-3.5 py-2.5 rounded-xl bg-slate-950 border border-slate-800 text-xs text-slate-100 placeholder-slate-600 focus:outline-none focus:border-sky-500 transition-colors"
              />
            </div>

            <div>
              <label className="text-[11px] font-bold text-slate-300 block mb-1">
                Target URL (Public Web Application) *
              </label>
              <div className="relative">
                <input
                  type="text"
                  value={targetUrl}
                  onChange={(e) => setTargetUrl(e.target.value)}
                  placeholder="https://example.com"
                  className="w-full px-3.5 py-2.5 pr-24 rounded-xl bg-slate-950 border border-slate-800 text-xs font-mono text-slate-100 placeholder-slate-600 focus:outline-none focus:border-sky-500 transition-colors"
                />
                <button
                  onClick={handleValidateUrl}
                  disabled={isValidating || !targetUrl.trim()}
                  className="absolute right-1.5 top-1.5 bottom-1.5 px-3 rounded-lg bg-slate-800 hover:bg-slate-700 text-sky-400 text-[11px] font-bold border border-slate-700 transition-colors disabled:opacity-50"
                >
                  {isValidating ? 'Checking...' : 'Validate URL'}
                </button>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="text-[11px] font-bold text-slate-300 block mb-1">
                  Environment
                </label>
                <select
                  value={environment}
                  onChange={(e) => setEnvironment(e.target.value as any)}
                  className="w-full px-3.5 py-2.5 rounded-xl bg-slate-950 border border-slate-800 text-xs text-slate-100 focus:outline-none focus:border-sky-500 transition-colors"
                >
                  <option value="STAGING">STAGING</option>
                  <option value="PRODUCTION">PRODUCTION</option>
                  <option value="QA">QA CLUSTER</option>
                  <option value="DEV">DEV</option>
                </select>
              </div>

              <div>
                <label className="text-[11px] font-bold text-slate-300 block mb-1">
                  Authentication
                </label>
                <select
                  value={authType}
                  onChange={(e) => setAuthType(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl bg-slate-950 border border-slate-800 text-xs text-slate-100 focus:outline-none focus:border-sky-500 transition-colors"
                >
                  <option value="NONE">Public / Anonymous</option>
                  <option value="BASIC">Basic Auth (Future)</option>
                  <option value="BEARER">Bearer Token (Future)</option>
                </select>
              </div>
            </div>

            <div>
              <label className="text-[11px] font-bold text-slate-300 block mb-1">
                Description (Optional)
              </label>
              <textarea
                rows={2}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Scope and purpose of this test target..."
                className="w-full px-3.5 py-2 rounded-xl bg-slate-950 border border-slate-800 text-xs text-slate-100 placeholder-slate-600 focus:outline-none focus:border-sky-500 transition-colors resize-none"
              />
            </div>

            {/* Validation Feedback Card */}
            {validationResult && (
              <div
                className={`p-3.5 rounded-xl border text-xs space-y-1.5 ${
                  validationResult.is_valid
                    ? 'bg-emerald-950/30 border-emerald-500/30 text-emerald-300'
                    : 'bg-rose-950/30 border-rose-500/30 text-rose-300'
                }`}
              >
                <div className="flex items-center justify-between font-bold">
                  <span className="flex items-center gap-1.5">
                    {validationResult.is_valid ? (
                      <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                    ) : (
                      <XCircle className="w-4 h-4 text-rose-400" />
                    )}
                    {validationResult.is_valid ? 'URL Format & Security Approved' : 'URL Validation Failed'}
                  </span>
                  <span className="text-[10px] uppercase font-mono">
                    {validationResult.is_valid ? 'PASSED' : 'BLOCKED'}
                  </span>
                </div>

                {validationResult.is_valid ? (
                  <div className="text-[11px] space-y-1 text-slate-300 font-mono pt-1">
                    <p>✓ Protocol: {validationResult.scheme?.toUpperCase()} (Port {validationResult.port})</p>
                    <p>✓ Hostname: {validationResult.hostname}</p>
                    <p>✓ Resolved IP: {validationResult.primary_ip || 'Public DNS Record Verified'}</p>
                    <p className="text-emerald-400 font-sans font-semibold">✓ Target is reachable and safe for black-box scan.</p>
                  </div>
                ) : (
                  <p className="text-xs text-rose-200 mt-1">
                    {validationResult.error}
                  </p>
                )}
              </div>
            )}

            <div className="pt-2 flex gap-3">
              <button
                onClick={() => handleStartScan()}
                disabled={isScanning}
                className="flex-1 py-2.5 bg-sky-500 hover:bg-sky-400 text-slate-950 rounded-xl text-xs font-black transition-all shadow-md shadow-sky-500/20 active:scale-95 disabled:opacity-50"
              >
                {isScanning ? 'Executing Scan...' : 'Onboard & Start QA Scan'}
              </button>
            </div>
          </div>
        </div>

        {/* RECENT TARGET APPLICATIONS LIST (Right 7 cols) */}
        <div className="lg:col-span-7 bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-xl space-y-4">
          <div className="flex items-center justify-between border-b border-slate-800 pb-3">
            <div className="flex items-center gap-2">
              <Globe className="w-4 h-4 text-sky-400" />
              <h2 className="text-sm font-bold text-white uppercase tracking-wider">
                Registered Target Applications ({targets.length})
              </h2>
            </div>
            <button
              onClick={loadTargets}
              className="text-xs text-slate-400 hover:text-sky-400 flex items-center gap-1 transition-colors"
            >
              <RefreshCw className="w-3 h-3" />
              <span>Refresh</span>
            </button>
          </div>

          {loadingTargets ? (
            <div className="p-8 text-center text-slate-400 text-xs flex items-center justify-center gap-2">
              <RefreshCw className="w-4 h-4 animate-spin text-sky-400" />
              <span>Loading targets...</span>
            </div>
          ) : targets.length === 0 ? (
            <div className="p-8 text-center text-slate-400 text-xs border border-dashed border-slate-800 rounded-xl">
              No external targets registered yet. Enter a URL above to start your first black-box QA scan.
            </div>
          ) : (
            <div className="space-y-2.5 max-h-[460px] overflow-y-auto pr-1">
              {targets.map((t) => {
                const isSelected = selectedTargetId === t.id;
                return (
                  <div
                    key={t.id}
                    onClick={() => {
                      setSelectedTargetId(t.id);
                      loadTargetScanDetail(t.id);
                    }}
                    className={`p-4 rounded-xl border transition-all cursor-pointer flex flex-col md:flex-row md:items-center justify-between gap-3 ${
                      isSelected
                        ? 'bg-sky-950/20 border-sky-500/40 shadow-lg shadow-sky-500/5'
                        : 'bg-slate-950/60 border-slate-800 hover:border-slate-700 hover:bg-slate-900/60'
                    }`}
                  >
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-bold text-white">{t.name}</span>
                        <span className="px-1.5 py-0.5 rounded text-[9px] font-extrabold bg-slate-800 text-slate-300 border border-slate-700 font-mono">
                          {t.environment}
                        </span>
                        <span
                          className={`px-1.5 py-0.5 rounded text-[9px] font-extrabold ${
                            t.status === 'COMPLETED'
                              ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                              : t.status === 'SCANNING'
                              ? 'bg-sky-500/20 text-sky-400 border border-sky-500/30 animate-pulse'
                              : 'bg-rose-500/20 text-rose-400 border border-rose-500/30'
                          }`}
                        >
                          {t.status}
                        </span>
                      </div>

                      <div className="flex items-center gap-2 text-xs font-mono text-slate-400">
                        <ExternalLink className="w-3 h-3 text-slate-400" />
                        <span className="truncate max-w-xs">{t.url}</span>
                      </div>

                      <p className="text-[11px] text-slate-400">
                        Last Scan: {t.last_scan_at ? new Date(t.last_scan_at).toLocaleTimeString() : 'Never scanned'}
                      </p>
                    </div>

                    <div className="flex items-center gap-3">
                      {/* Risk Score Pill */}
                      <div className="text-right">
                        <span className="text-[10px] uppercase font-bold text-slate-400 block">Risk Score</span>
                        <div className="flex items-center gap-1.5">
                          <span
                            className={`text-sm font-black ${
                              t.last_risk_score <= 30
                                ? 'text-emerald-400'
                                : t.last_risk_score <= 60
                                ? 'text-amber-400'
                                : 'text-rose-400'
                            }`}
                          >
                            {t.last_risk_score}
                          </span>
                          <span className="text-[10px] text-slate-400">/100</span>
                        </div>
                      </div>

                      {/* Quick Action Button */}
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          handleStartScan(t.id);
                        }}
                        disabled={isScanning}
                        className="px-3 py-1.5 bg-slate-800 hover:bg-sky-500 hover:text-slate-950 text-slate-200 rounded-lg text-xs font-bold border border-slate-700 transition-all active:scale-95 disabled:opacity-50"
                      >
                        Scan Now
                      </button>

                      <button
                        onClick={(e) => handleDeleteTarget(t.id, e)}
                        className="p-1.5 rounded-lg text-slate-400 hover:text-rose-400 hover:bg-slate-800 transition-colors"
                        title="Delete target"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {/* SCAN PROGRESS MODAL (Live Stage Pipeline) */}
      {isScanning && (
        <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-md z-50 flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 lg:p-8 max-w-xl w-full shadow-2xl space-y-6 animate-scaleIn">
            <div className="flex items-center justify-between border-b border-slate-800 pb-4">
              <div className="flex items-center gap-3">
                <div className="p-2 rounded-xl bg-sky-500/10 border border-sky-500/20 text-sky-400 animate-spin">
                  <RefreshCw className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-base font-bold text-white">QA Black-Box Scan in Progress</h3>
                  <p className="text-xs text-slate-400 mt-0.5">Running deterministic checks against {targetUrl}</p>
                </div>
              </div>
              <span className="text-lg font-black text-sky-400 font-mono">{scanProgressPct}%</span>
            </div>

            {/* Progress Bar */}
            <div className="w-full h-2 bg-slate-950 rounded-full overflow-hidden border border-slate-800">
              <div
                className="h-full bg-gradient-to-r from-sky-500 to-emerald-400 transition-all duration-300 ease-out"
                style={{ width: `${scanProgressPct}%` }}
              />
            </div>

            {/* Sequential Scan Stages List */}
            <div className="space-y-2 max-h-72 overflow-y-auto pr-1">
              {SCAN_STAGES.map((stg, idx) => {
                const isCompleted = idx < scanProgressStage;
                const isCurrent = idx === scanProgressStage;
                return (
                  <div
                    key={idx}
                    className={`flex items-center justify-between p-2.5 rounded-lg text-xs transition-colors ${
                      isCurrent
                        ? 'bg-sky-500/10 border border-sky-500/30 text-sky-300'
                        : isCompleted
                        ? 'bg-slate-950/60 text-slate-300 border border-slate-800/50'
                        : 'text-slate-400 opacity-60'
                    }`}
                  >
                    <div className="flex items-center gap-2.5">
                      {isCompleted ? (
                        <CheckCircle2 className="w-4 h-4 text-emerald-400 flex-shrink-0" />
                      ) : isCurrent ? (
                        <RefreshCw className="w-4 h-4 text-sky-400 animate-spin flex-shrink-0" />
                      ) : (
                        <div className="w-4 h-4 rounded-full border border-slate-700 flex items-center justify-center text-[9px] font-mono text-slate-400 flex-shrink-0">
                          {idx + 1}
                        </div>
                      )}
                      <div>
                        <span className="font-semibold block">{stg.name}</span>
                        <span className="text-[10px] text-slate-400">{stg.desc}</span>
                      </div>
                    </div>

                    <span className="text-[10px] font-mono font-bold uppercase">
                      {isCompleted ? 'DONE' : isCurrent ? 'RUNNING' : 'QUEUED'}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      )}

      {/* SCAN RESULTS DASHBOARD */}
      {currentScanDetail ? (
        <div className="space-y-6">
          
          {/* Results Summary Bar */}
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-xl">
            <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6">
              
              {/* Target & Scan Identity */}
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-mono font-bold text-sky-400">#{currentScanDetail.scan_code}</span>
                  <span className="text-slate-400">•</span>
                  <span className="text-base font-black text-white">{currentScanDetail.target.name}</span>
                  <span className="px-1.5 py-0.5 rounded text-[9px] font-extrabold bg-slate-800 text-slate-300 border border-slate-700">
                    {currentScanDetail.target.environment}
                  </span>
                </div>
                <div className="flex items-center gap-3 text-xs text-slate-400 font-mono">
                  <span>URL: {currentScanDetail.target.url}</span>
                  <span>•</span>
                  <span>Duration: {currentScanDetail.duration_ms}ms</span>
                  <span>•</span>
                  <span>Scanned: {new Date(currentScanDetail.started_at).toLocaleTimeString()}</span>
                </div>
              </div>

              {/* Quality Gate Verdict & Risk Score */}
              <div className="flex items-center gap-6">
                
                {/* Risk Score Widget */}
                <div className="flex items-center gap-3 p-3 rounded-xl bg-slate-950 border border-slate-800">
                  <div className="text-right">
                    <span className="text-[10px] uppercase font-bold text-slate-400 block">Deterministic Risk</span>
                    <span
                      className={`text-xs font-extrabold uppercase ${
                        currentScanDetail.risk_score <= 30
                          ? 'text-emerald-400'
                          : currentScanDetail.risk_score <= 60
                          ? 'text-amber-400'
                          : 'text-rose-400'
                      }`}
                    >
                      {currentScanDetail.risk_level} RISK
                    </span>
                  </div>
                  <div
                    className={`text-2xl font-black px-3 py-1 rounded-lg border font-mono ${
                      currentScanDetail.risk_score <= 30
                        ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30'
                        : currentScanDetail.risk_score <= 60
                        ? 'bg-amber-500/10 text-amber-400 border-amber-500/30'
                        : 'bg-rose-500/10 text-rose-400 border-rose-500/30'
                    }`}
                  >
                    {currentScanDetail.risk_score}
                  </div>
                </div>

                {/* Gate Decision Badge */}
                <div
                  className={`px-5 py-3 rounded-xl border flex flex-col items-center justify-center ${
                    currentScanDetail.quality_gate_decision === 'SAFE TO REVIEW' || currentScanDetail.quality_gate_decision === 'SHIP'
                      ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400'
                      : currentScanDetail.quality_gate_decision === 'CONDITIONAL'
                      ? 'bg-amber-500/10 border-amber-500/30 text-amber-400'
                      : 'bg-rose-500/10 border-rose-500/30 text-rose-400'
                  }`}
                >
                  <span className="text-[10px] uppercase font-extrabold tracking-wider opacity-80">QUALITY GATE</span>
                  <span className="text-sm font-black tracking-tight">{currentScanDetail.quality_gate_decision}</span>
                </div>
              </div>
            </div>

            {/* KPI Summary Row */}
            <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 mt-6 pt-6 border-t border-slate-800/80">
              <div className="p-3 rounded-xl bg-slate-950/60 border border-slate-800">
                <span className="text-[10px] uppercase font-bold text-slate-400 block">Total Checks</span>
                <span className="text-lg font-black text-white">{currentScanDetail.counts.total_checks}</span>
              </div>
              <div className="p-3 rounded-xl bg-emerald-950/20 border border-emerald-500/20">
                <span className="text-[10px] uppercase font-bold text-emerald-400 block">Passed Checks</span>
                <span className="text-lg font-black text-emerald-400">{currentScanDetail.counts.passed}</span>
              </div>
              <div className="p-3 rounded-xl bg-amber-950/20 border border-amber-500/20">
                <span className="text-[10px] uppercase font-bold text-amber-400 block">Warnings</span>
                <span className="text-lg font-black text-amber-400">{currentScanDetail.counts.warnings}</span>
              </div>
              <div className="p-3 rounded-xl bg-rose-950/20 border border-rose-500/20">
                <span className="text-[10px] uppercase font-bold text-rose-400 block">Failures</span>
                <span className="text-lg font-black text-rose-400">{currentScanDetail.counts.failures}</span>
              </div>
              <div className="p-3 rounded-xl bg-rose-950/40 border border-rose-500/40">
                <span className="text-[10px] uppercase font-bold text-rose-400 block">Critical Blockers</span>
                <span className="text-lg font-black text-rose-400">{currentScanDetail.counts.critical}</span>
              </div>
            </div>

            {/* Optional Gemini AI Executive Summary Banner */}
            {currentScanDetail.ai_summary && (
              <div className="mt-4 p-4 rounded-xl bg-gradient-to-r from-sky-950/40 to-indigo-950/40 border border-sky-500/30 text-xs text-slate-200">
                <div className="flex items-center gap-2 mb-1">
                  <span className="text-[10px] font-extrabold uppercase tracking-wider text-sky-400">
                    🤖 Gemini AI Executive Synthesis
                  </span>
                  <span className="px-1.5 py-0.5 rounded text-[9px] font-bold bg-sky-500/20 text-sky-300 border border-sky-500/30">
                    ADVISORY ONLY
                  </span>
                </div>
                <p className="leading-relaxed italic">{currentScanDetail.ai_summary.replace('🤖 AI Release Executive Summary: ', '')}</p>
              </div>
            )}
          </div>

          {/* Grid: Multi-Factor Weights (Left) & Page Structure (Right) */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
            
            {/* Multi-Factor Breakdown (7 cols) */}
            <div className="lg:col-span-7 bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-xl space-y-4">
              <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                <div className="flex items-center gap-2">
                  <Cpu className="w-4 h-4 text-sky-400" />
                  <h3 className="text-sm font-bold text-white uppercase tracking-wider">
                    Deterministic Risk Factor Weights (100 Pt Scale)
                  </h3>
                </div>
                <span className="text-[10px] text-slate-400 font-mono">MATHEMATICAL GAUGES</span>
              </div>

              <div className="space-y-3">
                {currentScanDetail.factors.map((f, i) => (
                  <div key={i} className="p-3 rounded-xl bg-slate-950 border border-slate-800 text-xs space-y-1.5">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <span className="font-bold text-slate-200">{f.name}</span>
                        <span className="text-[10px] font-mono text-slate-400">({f.weight}% Max Weight)</span>
                      </div>
                      <div className="flex items-center gap-2">
                        <span className="font-mono font-black text-slate-100">{f.score} / {f.weight} pts</span>
                        <span
                          className={`px-1.5 py-0.5 rounded text-[9px] font-extrabold ${
                            f.status === 'NORMAL'
                              ? 'bg-emerald-500/20 text-emerald-400'
                              : f.status === 'WARNING'
                              ? 'bg-amber-500/20 text-amber-400'
                              : 'bg-rose-500/20 text-rose-400'
                          }`}
                        >
                          {f.status}
                        </span>
                      </div>
                    </div>

                    {/* Progress score contribution bar */}
                    <div className="w-full h-1.5 bg-slate-900 rounded-full overflow-hidden">
                      <div
                        className={`h-full ${
                          f.score === 0
                            ? 'bg-emerald-500'
                            : f.status === 'WARNING'
                            ? 'bg-amber-500'
                            : 'bg-rose-500'
                        }`}
                        style={{ width: `${Math.max((f.score / f.weight) * 100, 4)}%` }}
                      />
                    </div>

                    <p className="text-[11px] text-slate-400">{f.description}</p>
                  </div>
                ))}
              </div>
            </div>

            {/* Discovered Page Elements Inventory (5 cols) */}
            <div className="lg:col-span-5 bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-xl space-y-4">
              <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                <div className="flex items-center gap-2">
                  <Layers className="w-4 h-4 text-sky-400" />
                  <h3 className="text-sm font-bold text-white uppercase tracking-wider">
                    Discovered DOM Elements
                  </h3>
                </div>
                <span className="text-[10px] text-slate-400 font-mono">AUTOMATED INVENTORY</span>
              </div>

              <div className="p-3.5 rounded-xl bg-slate-950 border border-slate-800 text-xs">
                <span className="text-[10px] uppercase font-bold text-slate-400 block mb-1">Page Title</span>
                <p className="font-bold text-slate-200">
                  {currentScanDetail.dom_analysis.page_title || 'Untitled Web Document'}
                </p>
              </div>

              <div className="grid grid-cols-2 gap-2.5">
                <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 text-center">
                  <span className="text-[10px] uppercase font-bold text-slate-400 block">Links</span>
                  <span className="text-lg font-black text-sky-400">{currentScanDetail.dom_analysis.element_counts.links ?? 0}</span>
                </div>
                <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 text-center">
                  <span className="text-[10px] uppercase font-bold text-slate-400 block">Buttons</span>
                  <span className="text-lg font-black text-sky-400">{currentScanDetail.dom_analysis.element_counts.buttons ?? 0}</span>
                </div>
                <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 text-center">
                  <span className="text-[10px] uppercase font-bold text-slate-400 block">Forms</span>
                  <span className="text-lg font-black text-emerald-400">{currentScanDetail.dom_analysis.element_counts.forms ?? 0}</span>
                </div>
                <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 text-center">
                  <span className="text-[10px] uppercase font-bold text-slate-400 block">Inputs</span>
                  <span className="text-lg font-black text-emerald-400">{currentScanDetail.dom_analysis.element_counts.inputs ?? 0}</span>
                </div>
                <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 text-center">
                  <span className="text-[10px] uppercase font-bold text-slate-400 block">Images</span>
                  <span className="text-lg font-black text-amber-400">{currentScanDetail.dom_analysis.element_counts.images ?? 0}</span>
                </div>
                <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 text-center">
                  <span className="text-[10px] uppercase font-bold text-slate-400 block">H1 Headings</span>
                  <span className="text-lg font-black text-white">{currentScanDetail.dom_analysis.element_counts.h1_headings ?? 0}</span>
                </div>
              </div>

              {/* Actionable Recommendations List */}
              <div className="p-3.5 rounded-xl bg-slate-950 border border-slate-800 text-xs space-y-2">
                <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 block">
                  Actionable Recommendations
                </span>
                <ul className="space-y-1 text-slate-300">
                  {currentScanDetail.recommendations.map((rec, i) => (
                    <li key={i} className="flex items-start gap-2">
                      <span className="text-sky-400 mt-0.5">•</span>
                      <span>{rec}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          </div>

          {/* QA FINDINGS BREAKDOWN */}
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-xl space-y-5">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-slate-800 pb-4">
              <div className="flex items-center gap-2">
                <ShieldCheck className="w-5 h-5 text-sky-400" />
                <h3 className="text-sm font-bold text-white uppercase tracking-wider">
                  Check Findings ({filteredFindings.length} of {currentScanDetail.findings.length})
                </h3>
              </div>

              {/* Category Filter Pills */}
              <div className="flex items-center gap-1.5 flex-wrap">
                {[
                  'ALL',
                  'AVAILABILITY',
                  'PERFORMANCE',
                  'BROWSER_ERRORS',
                  'NETWORK',
                  'BROKEN_LINKS',
                  'RESOURCES',
                  'SECURITY_HEADERS',
                  'ACCESSIBILITY'
                ].map((cat) => (
                  <button
                    key={cat}
                    onClick={() => setActiveCategoryFilter(cat)}
                    className={`px-2.5 py-1 rounded-lg text-[11px] font-bold transition-all ${
                      activeCategoryFilter === cat
                        ? 'bg-sky-500 text-slate-950'
                        : 'bg-slate-950 text-slate-400 hover:text-slate-200 border border-slate-800'
                    }`}
                  >
                    {cat.replace('_', ' ')}
                  </button>
                ))}
              </div>
            </div>

            {/* Findings Cards List */}
            <div className="space-y-3">
              {filteredFindings.map((f) => {
                const isConverted = defectCreationMap[f.id] || f.defect_id;
                return (
                  <div
                    key={f.id}
                    className={`p-4 rounded-xl border transition-all space-y-3 ${
                      f.severity === 'CRITICAL'
                        ? 'bg-rose-950/20 border-rose-500/40'
                        : f.severity === 'HIGH'
                        ? 'bg-rose-950/10 border-rose-500/30'
                        : f.severity === 'WARNING'
                        ? 'bg-amber-950/10 border-amber-500/30'
                        : f.severity === 'PASS'
                        ? 'bg-slate-950/60 border-slate-800/80'
                        : 'bg-slate-950/40 border-slate-800'
                    }`}
                  >
                    <div className="flex flex-col md:flex-row md:items-center justify-between gap-2">
                      <div className="flex items-center gap-2.5">
                        <span
                          className={`px-2 py-0.5 rounded text-[10px] font-black uppercase tracking-wider ${
                            f.severity === 'CRITICAL'
                              ? 'bg-rose-500 text-white'
                              : f.severity === 'HIGH'
                              ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30'
                              : f.severity === 'WARNING'
                              ? 'bg-amber-500/20 text-amber-400 border border-amber-500/30'
                              : f.severity === 'PASS'
                              ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                              : 'bg-slate-800 text-slate-300'
                          }`}
                        >
                          {f.severity}
                        </span>
                        <span className="text-[10px] font-mono font-bold text-slate-400">[{f.category}]</span>
                        <h4 className="text-xs font-bold text-white">{f.title}</h4>
                      </div>

                      {/* Convert to Defect Action Button for Failures */}
                      {f.severity !== 'PASS' && (
                        <div className="flex items-center gap-2">
                          {isConverted ? (
                            <span className="px-2 py-1 rounded bg-rose-500/20 text-rose-300 text-[10px] font-mono font-bold border border-rose-500/30 flex items-center gap-1">
                              <Bug className="w-3 h-3" />
                              <span>{isConverted} Created</span>
                            </span>
                          ) : (
                            <button
                              onClick={() => handleCreateDefect(f)}
                              className="px-2.5 py-1 bg-slate-800 hover:bg-rose-500 hover:text-white text-rose-400 rounded-lg text-[10px] font-bold border border-slate-700 transition-all flex items-center gap-1 active:scale-95"
                            >
                              <Bug className="w-3 h-3" />
                              <span>Create Defect</span>
                            </button>
                          )}
                        </div>
                      )}
                    </div>

                    <p className="text-xs text-slate-300 leading-relaxed">{f.description}</p>

                    {/* Evidence & Expected/Actual Grid */}
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-2.5 text-[11px] pt-1">
                      <div className="p-2.5 rounded-lg bg-slate-950 border border-slate-800">
                        <span className="text-[9px] uppercase font-bold text-slate-400 block mb-0.5">Observed Evidence</span>
                        <p className="font-mono text-slate-300 truncate" title={f.evidence}>{f.evidence || 'N/A'}</p>
                      </div>
                      <div className="p-2.5 rounded-lg bg-slate-950 border border-slate-800">
                        <span className="text-[9px] uppercase font-bold text-slate-400 block mb-0.5">Expected Behavior</span>
                        <p className="text-slate-300">{f.expected || 'N/A'}</p>
                      </div>
                      <div className="p-2.5 rounded-lg bg-slate-950 border border-slate-800">
                        <span className="text-[9px] uppercase font-bold text-slate-400 block mb-0.5">Actionable Fix</span>
                        <p className="text-sky-400 font-medium">{f.recommendation || 'N/A'}</p>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* AUTO-DISCOVERED TEST CASES (TC-AUTO-xxx) */}
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-xl space-y-4">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div className="flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-sky-400" />
                <h3 className="text-sm font-bold text-white uppercase tracking-wider">
                  Suggested / Auto-Discovered Test Cases ({currentScanDetail.suggested_tests.length})
                </h3>
              </div>
              <span className="text-[10px] text-slate-400 font-mono">DERIVED FROM DOM ANALYSIS</span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {currentScanDetail.suggested_tests.map((tc) => (
                <div key={tc.test_id} className="p-4 rounded-xl bg-slate-950 border border-slate-800 text-xs space-y-2">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <span className="font-mono font-bold text-sky-400 text-[11px]">{tc.test_id}</span>
                      <span className="px-1.5 py-0.5 rounded text-[9px] font-bold bg-slate-800 text-slate-300">
                        {tc.module}
                      </span>
                    </div>
                    <span className="px-1.5 py-0.5 rounded text-[9px] font-extrabold bg-sky-500/10 text-sky-400 border border-sky-500/20">
                      {tc.priority}
                    </span>
                  </div>

                  <h4 className="font-bold text-white">{tc.title}</h4>
                  <p className="text-slate-400 text-[11px]">
                    <strong>Preconditions:</strong> {tc.preconditions}
                  </p>
                  
                  <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800 font-mono text-[10px] text-slate-300 whitespace-pre-line">
                    {tc.steps}
                  </div>

                  <div className="text-[11px] text-slate-300">
                    <span className="font-semibold text-emerald-400">Expected Result: </span>
                    {tc.expected_result}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      ) : null}

      {/* PRINTABLE QA REPORT MODAL */}
      {showReportModal && currentScanDetail && (
        <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-md z-50 flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 lg:p-8 max-w-3xl w-full shadow-2xl space-y-6 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b border-slate-800 pb-4">
              <div>
                <h3 className="text-lg font-black text-white">ReleasePilot QA Audit Report</h3>
                <p className="text-xs text-slate-400 font-mono">Target: {currentScanDetail.target.url} • #{currentScanDetail.scan_code}</p>
              </div>
              <div className="flex items-center gap-2">
                <button
                  onClick={() => window.print()}
                  className="px-3 py-1.5 bg-sky-500 text-slate-950 rounded-lg text-xs font-bold flex items-center gap-1.5"
                >
                  <Printer className="w-3.5 h-3.5" />
                  <span>Print Report</span>
                </button>
                <button
                  onClick={() => setShowReportModal(false)}
                  className="px-3 py-1.5 bg-slate-800 text-slate-300 rounded-lg text-xs font-bold hover:bg-slate-700"
                >
                  Close
                </button>
              </div>
            </div>

            <div className="space-y-4 text-xs">
              <div className="grid grid-cols-2 gap-3 p-3 rounded-xl bg-slate-950 border border-slate-800 font-mono">
                <div>
                  <span className="text-slate-400">Risk Score:</span> {currentScanDetail.risk_score} / 100 ({currentScanDetail.risk_level})
                </div>
                <div>
                  <span className="text-slate-400">Gate Decision:</span> <strong>{currentScanDetail.quality_gate_decision}</strong>
                </div>
                <div>
                  <span className="text-slate-400">Passed Checks:</span> {currentScanDetail.counts.passed} / {currentScanDetail.counts.total_checks}
                </div>
                <div>
                  <span className="text-slate-400">Execution Time:</span> {currentScanDetail.duration_ms}ms
                </div>
              </div>

              <div>
                <h4 className="font-bold text-white mb-2 uppercase text-[11px] tracking-wider">Executive Recommendations</h4>
                <ul className="list-disc list-inside space-y-1 text-slate-300">
                  {currentScanDetail.recommendations.map((r, i) => (
                    <li key={i}>{r}</li>
                  ))}
                </ul>
              </div>

              <div>
                <h4 className="font-bold text-white mb-2 uppercase text-[11px] tracking-wider">
                  Critical & High Severity Findings ({currentScanDetail.findings.filter(f => f.severity in { CRITICAL: 1, HIGH: 1, WARNING: 1 }).length})
                </h4>
                <div className="space-y-2">
                  {currentScanDetail.findings
                    .filter((f) => f.severity !== 'PASS')
                    .map((f) => (
                      <div key={f.id} className="p-2.5 rounded-lg bg-slate-950 border border-slate-800">
                        <div className="flex items-center gap-2 font-bold text-slate-200">
                          <span className="text-rose-400">[{f.severity}]</span>
                          <span>{f.title}</span>
                        </div>
                        <p className="text-[11px] text-slate-400 mt-1">{f.description}</p>
                      </div>
                    ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default TargetApplicationsView;
