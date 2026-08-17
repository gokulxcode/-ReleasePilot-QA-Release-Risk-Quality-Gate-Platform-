import axios from 'axios';

const api = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json',
  },
});

// Attach JWT token to requests if present in localStorage
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('workhub_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// WorkHub APIs
export const workhubApi = {
  login: (email: string, password: string) => api.post('/auth/login', { email, password }),
  logout: () => api.post('/auth/logout'),
  getMe: () => api.get('/users/me'),
  getDashboardSummary: () => api.get('/dashboard/summary'),
  getProjects: () => api.get('/projects'),
  getProject: (id: number) => api.get(`/projects/${id}`),
  createProject: (data: any) => api.post('/projects', data),
  updateProject: (id: number, data: any) => api.put(`/projects/${id}`, data),
  deleteProject: (id: number) => api.delete(`/projects/${id}`),
  getTasks: (params?: any) => api.get('/tasks', { params }),
  getTask: (id: number) => api.get(`/tasks/${id}`),
  createTask: (data: any) => api.post('/tasks', data),
  updateTask: (id: number, data: any) => api.put(`/tasks/${id}`, data),
  deleteTask: (id: number) => api.delete(`/tasks/${id}`),
  getTaskComments: (taskId: number) => api.get(`/tasks/${taskId}/comments`),
  addComment: (taskId: number, content: string) => api.post(`/tasks/${taskId}/comments`, { content }),
  search: (q: string) => api.get('/search', { params: { q } }),
  getNotifications: () => api.get('/notifications'),
  markNotificationRead: (id: number) => api.put(`/notifications/${id}/read`),
  getAdminUsers: () => api.get('/admin/users'),
  calculateCart: (items: any[]) => api.post('/payments/calculate-cart', { items }),
  checkout: (items: any[], idempotency_key?: string) => api.post('/payments/checkout', { items, idempotency_key }),
};

// ReleasePilot APIs
export const releasePilotApi = {
  getReleases: () => api.get('/releases'),
  getRelease: (id: number) => api.get(`/releases/${id}`),
  compareReleases: (v1: string, v2: string) => api.get(`/releases/compare/${v1}/${v2}`),
  getRiskAssessment: (releaseId: number) => api.get(`/risk/${releaseId}`),
  analyzeRisk: (releaseId: number) => api.post('/risk/analyze', { release_id: releaseId }),
  getTestCases: (params?: any) => api.get('/test-cases', { params }),
  createTestCase: (data: any) => api.post('/test-cases', data),
  generateTestCasesAi: (requirement_text: string, module_name?: string) => 
    api.post('/test-cases/generate', { requirement_text, module_name }),
  getTestRuns: (releaseId?: number) => api.get('/test-runs', { params: { release_id: releaseId } }),
  getTestRunDetails: (runId: string) => api.get(`/test-runs/${runId}`),
  executeTestSuite: (releaseId: number, suiteType: string = 'ALL') =>
    api.post('/test-runs/execute', { release_id: releaseId, suite_type: suiteType }),
  getApiEndpoints: () => api.get('/api-monitor/endpoints'),
  getContractValidation: () => api.get('/api-monitor/contract-validation'),
  getRbacMatrix: () => api.get('/permissions/matrix'),
  getFailureLabStatus: () => api.get('/failure/status'),
  toggleFailure: (failure_key: string, active: boolean) =>
    api.post('/failure/toggle', { failure_key, active }),
  resetFailures: () => api.post('/failure/reset'),
  getRcaReport: (scenarioKey: string, requestId?: string) =>
    api.get(`/rca/analyze/${scenarioKey}`, { params: { request_id: requestId } }),
  getTraces: (limit: number = 50) => api.get('/traces', { params: { limit } }),
  getTraceDetail: (requestId: string) => api.get(`/traces/${requestId}`),
  getDefects: (params?: any) => api.get('/defects', { params }),
  getDefect: (bugId: string) => api.get(`/defects/${bugId}`),
  createDefect: (data: any) => api.post('/defects', data),
  updateDefect: (bugId: string, data: any) => api.put(`/defects/${bugId}`, data),
  getRegressionAnalysis: (releaseId: number) => api.get(`/regression/${releaseId}`),
  evaluateReleaseGate: (releaseId: number) => api.get(`/release-gate/evaluate/${releaseId}`),
  getReleaseReport: (releaseId: number) => api.get(`/release-gate/report/${releaseId}`),
  getObservabilityMetrics: () => api.get('/observability/metrics'),
  getLogs: (params?: any) => api.get('/logs', { params }),

  // Target Applications & Black-Box Scanner APIs
  validateTargetUrl: (url: string) => api.post('/releasepilot/targets/validate', { url }),
  getTargets: () => api.get('/releasepilot/targets'),
  getTarget: (targetId: number) => api.get(`/releasepilot/targets/${targetId}`),
  createTarget: (data: { name: string; url: string; environment?: string; description?: string; auth_type?: string }) =>
    api.post('/releasepilot/targets', data),
  deleteTarget: (targetId: number) => api.delete(`/releasepilot/targets/${targetId}`),
  triggerTargetScan: (targetId: number) => api.post(`/releasepilot/targets/${targetId}/scan`),
  getScanStatus: (scanId: number) => api.get(`/releasepilot/scans/${scanId}`),
  getScanResults: (scanId: number) => api.get(`/releasepilot/scans/${scanId}/results`),
  createDefectFromFinding: (scanId: number, findingId: number, severity?: string, priority?: string) =>
    api.post(`/releasepilot/scans/${scanId}/create-defect`, { finding_id: findingId, severity, priority }),
  getScanReport: (scanId: number) => api.get(`/releasepilot/scans/${scanId}/report`),
};

export default api;
