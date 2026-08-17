import React, { useState, useEffect } from 'react';
import { Navbar } from './components/common/Navbar';
import { Sidebar, NavTab } from './components/common/Sidebar';
import { OverviewView } from './components/releasepilot/OverviewView';
import { TargetApplicationsView } from './components/releasepilot/TargetApplicationsView';
import { ReleasesView } from './components/releasepilot/ReleasesView';
import { RiskAnalysisView } from './components/releasepilot/RiskAnalysisView';
import { TestCasesView } from './components/releasepilot/TestCasesView';
import { TestRunsView } from './components/releasepilot/TestRunsView';
import { ApiMonitorView } from './components/releasepilot/ApiMonitorView';
import { PermissionsView } from './components/releasepilot/PermissionsView';
import { FailureLabView } from './components/releasepilot/FailureLabView';
import { RcaView } from './components/releasepilot/RcaView';
import { DefectsView } from './components/releasepilot/DefectsView';
import { RegressionView } from './components/releasepilot/RegressionView';
import { ReleaseGateView } from './components/releasepilot/ReleaseGateView';
import { ObservabilityView } from './components/releasepilot/ObservabilityView';
import { LogsView } from './components/releasepilot/LogsView';
import { InterviewDemoModal } from './components/releasepilot/InterviewDemoModal';
import { WorkHubApp } from './components/workhub/WorkHubApp';
import { releasePilotApi, workhubApi } from './services/api';
import { Release, TestRunSummary, UserRole } from './types';

export function App() {
  const [currentApp, setCurrentApp] = useState<'releasepilot' | 'workhub'>('releasepilot');
  const [activeTab, setActiveTab] = useState<NavTab>('overview');
  const [releases, setReleases] = useState<Release[]>([]);
  const [selectedReleaseId, setSelectedReleaseId] = useState<number>(2); // Default v2.4.0
  const [latestRun, setLatestRun] = useState<TestRunSummary | null>(null);
  const [activeChaosCount, setActiveChaosCount] = useState<number>(0);
  const [openDefectsCount, setOpenDefectsCount] = useState<number>(0);
  const [rcaScenario, setRcaScenario] = useState<string>('auth_leak');
  const [showInterviewModal, setShowInterviewModal] = useState<boolean>(false);
  const [activeRole, setActiveRole] = useState<UserRole>('ADMIN');

  useEffect(() => {
    loadInitialData();
  }, []);

  useEffect(() => {
    if (selectedReleaseId) {
      loadReleaseContext(selectedReleaseId);
    }
  }, [selectedReleaseId]);

  const loadInitialData = async () => {
    try {
      const [relRes, chaosRes, defRes] = await Promise.all([
        releasePilotApi.getReleases(),
        releasePilotApi.getFailureLabStatus(),
        releasePilotApi.getDefects({ status_filter: 'OPEN' })
      ]);
      setReleases(relRes.data);
      setActiveChaosCount(chaosRes.data.active_failures_count);
      setOpenDefectsCount(defRes.data.length);

      if (relRes.data.length > 0) {
        const v24 = relRes.data.find((r: Release) => r.version === 'v2.4.0') || relRes.data[0];
        setSelectedReleaseId(v24.id);
      }
    } catch (err) {
      console.error("Failed to load initial data", err);
    }
  };

  const loadReleaseContext = async (relId: number) => {
    try {
      const runsRes = await releasePilotApi.getTestRuns(relId);
      if (runsRes.data.length > 0) {
        const detailRes = await releasePilotApi.getTestRunDetails(runsRes.data[0].run_id);
        setLatestRun(detailRes.data);
      } else {
        setLatestRun(null);
      }
    } catch (err) {
      console.error(err);
    }
  };

  const handleExecuteSuite = async () => {
    try {
      const res = await releasePilotApi.executeTestSuite(selectedReleaseId, 'ALL');
      setLatestRun(res.data);
      loadInitialData();
      setActiveTab('test-runs');
    } catch (err: any) {
      alert(`Suite execution failed: ${err.message}`);
    }
  };

  const handleNavigateToRca = (scenario: string = 'auth_leak') => {
    setRcaScenario(scenario);
    setActiveTab('rca');
    setCurrentApp('releasepilot');
  };

  const handleSwitchRole = async (newRole: UserRole) => {
    setActiveRole(newRole);
    const email = newRole === 'ADMIN' ? 'admin@workhub.com' : newRole === 'MANAGER' ? 'manager@workhub.com' : 'employee@workhub.com';
    const pass = newRole === 'ADMIN' ? 'admin123' : newRole === 'MANAGER' ? 'manager123' : 'employee123';
    try {
      const res = await workhubApi.login(email, pass);
      localStorage.setItem('workhub_token', res.data.access_token);
      localStorage.setItem('workhub_user', JSON.stringify(res.data.user));
    } catch (e) {
      console.error(e);
    }
  };

  const currentRelease = releases.find(r => r.id === selectedReleaseId) || releases[0] || {
    id: 2,
    version: 'v2.4.0',
    release_date: '2026-08-16',
    environment: 'STAGING',
    changed_components: ['AuthMiddleware', 'PaymentAPI', 'CartService', 'SearchService'],
    test_status: 'FAILED',
    risk_score: 87,
    decision: 'BLOCK',
    created_at: ''
  };

  return (
    <div className="flex h-screen w-full flex-col bg-slate-950 text-slate-100 antialiased overflow-hidden font-sans">
      
      {/* Top Navbar with App Switcher & Interview Tour trigger */}
      <Navbar
        currentApp={currentApp}
        setCurrentApp={setCurrentApp}
        releases={releases}
        selectedReleaseId={selectedReleaseId}
        setSelectedReleaseId={setSelectedReleaseId}
        onOpenInterviewDemo={() => setShowInterviewModal(true)}
        activeChaosCount={activeChaosCount}
        activeRole={activeRole}
        onSwitchRole={handleSwitchRole}
      />

      {/* Main Container Layout */}
      <div className="flex flex-1 overflow-hidden">
        
        {currentApp === 'workhub' ? (
          /* WORKHUB APPLICATION VIEW */
          <WorkHubApp 
            onNavigateToRca={() => handleNavigateToRca('auth_leak')} 
            activeRole={activeRole} 
            onSwitchRole={handleSwitchRole} 
          />
        ) : (
          /* RELEASEPILOT QA PLATFORM VIEW */
          <>
            <Sidebar
              activeTab={activeTab}
              setActiveTab={setActiveTab}
              failedCount={latestRun?.failed ?? 0}
              openDefectsCount={openDefectsCount}
              activeChaosCount={activeChaosCount}
            />

            <main className="flex-1 overflow-y-auto p-6 lg:p-8 bg-slate-950">
              <div className="max-w-7xl mx-auto">
                {activeTab === 'overview' && (
                  <OverviewView
                    release={currentRelease}
                    latestRun={latestRun}
                    onNavigate={setActiveTab}
                    onExecuteSuite={handleExecuteSuite}
                  />
                )}
                {activeTab === 'targets' && <TargetApplicationsView />}
                {activeTab === 'releases' && (
                  <ReleasesView
                    releases={releases}
                    selectedReleaseId={selectedReleaseId}
                    onSelectRelease={setSelectedReleaseId}
                  />
                )}
                {activeTab === 'risk' && (
                  <RiskAnalysisView selectedReleaseId={selectedReleaseId} />
                )}
                {activeTab === 'test-cases' && <TestCasesView />}
                {activeTab === 'test-runs' && (
                  <TestRunsView
                    selectedReleaseId={selectedReleaseId}
                    onRefreshReleases={loadInitialData}
                  />
                )}
                {activeTab === 'api-monitor' && <ApiMonitorView />}
                {activeTab === 'permissions' && <PermissionsView />}
                {activeTab === 'failure-lab' && (
                  <FailureLabView
                    onChaosChanged={loadInitialData}
                    onNavigateToRca={handleNavigateToRca}
                  />
                )}
                {activeTab === 'rca' && <RcaView initialScenario={rcaScenario} />}
                {activeTab === 'defects' && <DefectsView />}
                {activeTab === 'regression' && (
                  <RegressionView selectedReleaseId={selectedReleaseId} />
                )}
                {activeTab === 'release-gate' && (
                  <ReleaseGateView selectedReleaseId={selectedReleaseId} />
                )}
                {activeTab === 'observability' && <ObservabilityView />}
                {activeTab === 'logs' && <LogsView />}
              </div>
            </main>
          </>
        )}
      </div>

      {/* Guided Interview Demo Modal */}
      <InterviewDemoModal
        isOpen={showInterviewModal}
        onClose={() => setShowInterviewModal(false)}
        onNavigateTab={setActiveTab}
        onSwitchToWorkHub={() => setCurrentApp('workhub')}
        onSwitchToReleasePilot={() => setCurrentApp('releasepilot')}
        onSelectRelease={setSelectedReleaseId}
      />
    </div>
  );
}

export default App;
