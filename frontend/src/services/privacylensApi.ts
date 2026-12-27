import { apiClient } from '@/services/apiClient';
import type {
  APKUploadItem,
  APKUploadListResponse,
  AnalysisDetailResponse,
  AnalysisListResponse,
  AnalysisStatusResponse,
  ApplicationListResponse,
  ComparisonDiffPayload,
  ExperienceMode,
  HealthResponse,
  IdentityComparisonPayload,
  IdentityReferenceItem,
  OpenAppResponse,
  PermissionCatalogResponse,
  PlayUrlInspectResponse,
  SDKCatalogItem,
  SavedComparisonSummary,
  SettingsResponse,
  ThemeMode,
  TimelinePackageDetail,
  TimelinePackageSummary,
} from '@/types/api';

export async function fetchHealth(): Promise<HealthResponse> {
  const { data } = await apiClient.get<HealthResponse>('/health');
  return data;
}

export async function fetchApps(params?: {
  q?: string;
  category?: string;
  source?: string;
  include_demo?: boolean;
}): Promise<ApplicationListResponse> {
  const { data } = await apiClient.get<ApplicationListResponse>('/apps', { params });
  return data;
}

export async function openCatalogApp(payload: {
  package_name: string;
  source?: 'google_play' | 'fdroid' | 'auto';
}): Promise<OpenAppResponse> {
  const { data } = await apiClient.post<OpenAppResponse>('/apps/open', payload);
  return data;
}

export async function inspectPlayUrl(url: string): Promise<PlayUrlInspectResponse> {
  const { data } = await apiClient.post<PlayUrlInspectResponse>('/apps/play-url-inspect', { url });
  return data;
}

export async function fetchAnalyses(params?: {
  include_demo?: boolean;
}): Promise<AnalysisListResponse> {
  const { data } = await apiClient.get<AnalysisListResponse>('/analyses', { params });
  return data;
}

export async function fetchAnalysisDetail(analysisId: string): Promise<AnalysisDetailResponse> {
  const { data } = await apiClient.get<AnalysisDetailResponse>(`/analyses/${analysisId}`);
  return data;
}

export async function fetchAnalysisStatus(analysisId: string): Promise<AnalysisStatusResponse> {
  const { data } = await apiClient.get<AnalysisStatusResponse>(`/analyses/${analysisId}/status`);
  return data;
}

export async function startAnalysis(apkFileId: string): Promise<AnalysisStatusResponse> {
  const { data } = await apiClient.post<AnalysisStatusResponse>('/analyses', {
    apk_file_id: apkFileId,
  });
  return data;
}

export async function retryAnalysis(analysisId: string): Promise<AnalysisStatusResponse> {
  const { data } = await apiClient.post<AnalysisStatusResponse>(`/analyses/${analysisId}/retry`);
  return data;
}

export async function fetchUploads(): Promise<APKUploadListResponse> {
  const { data } = await apiClient.get<APKUploadListResponse>('/uploads');
  return data;
}

export async function deleteUpload(uploadId: string): Promise<void> {
  await apiClient.delete(`/uploads/${uploadId}`);
}

export async function uploadSampleApk(): Promise<APKUploadItem> {
  const { data } = await apiClient.post<APKUploadItem>('/uploads/sample');
  return data;
}

export async function deleteAnalysis(analysisId: string): Promise<void> {
  await apiClient.delete(`/analyses/${analysisId}`);
}

export async function uploadApkFile(
  file: File,
  onProgress?: (percent: number) => void
): Promise<APKUploadItem> {
  const formData = new FormData();
  formData.append('file', file);

  const { data } = await apiClient.post<APKUploadItem>('/uploads', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 60000,
    onUploadProgress: (event) => {
      if (event.total && onProgress) {
        onProgress(Math.min(100, Math.round((event.loaded * 100) / event.total)));
      }
    },
  });
  return data;
}

export async function fetchSettings(): Promise<SettingsResponse> {
  const { data } = await apiClient.get<SettingsResponse>('/settings');
  return data;
}

export async function fetchPermissionCatalog(params?: {
  category?: string;
  q?: string;
}): Promise<PermissionCatalogResponse> {
  const { data } = await apiClient.get<PermissionCatalogResponse>('/permissions', { params });
  return data;
}

export async function updateSettings(payload: {
  theme_mode?: ThemeMode;
  experience_mode?: ExperienceMode;
  notifications_enabled?: boolean;
}): Promise<SettingsResponse> {
  const { data } = await apiClient.patch<SettingsResponse>('/settings', payload);
  return data;
}

export async function fetchSdkCatalog(params?: {
  category?: string;
  q?: string;
}): Promise<{ total: number; categories: string[]; items: SDKCatalogItem[]; note: string }> {
  const { data } = await apiClient.get('/sdks/catalog', { params });
  return data;
}

export async function fetchIdentityReferences(): Promise<{
  total: number;
  items: IdentityReferenceItem[];
}> {
  const { data } = await apiClient.get('/identity/references');
  return data;
}

export async function createIdentityReference(payload: {
  package_name: string;
  display_name: string;
  developer_name?: string;
  expected_cert_sha256?: string;
  notes?: string;
}): Promise<IdentityReferenceItem> {
  const { data } = await apiClient.post('/identity/references', payload);
  return data;
}

export async function deleteIdentityReference(referenceId: string): Promise<void> {
  await apiClient.delete(`/identity/references/${referenceId}`);
}

export async function compareAppIdentity(payload: {
  analysis_id?: string;
  reference_id?: string;
  target_name?: string;
  target_package?: string;
  target_cert_sha256?: string;
}): Promise<{
  target: { app_label: string | null; package_name: string | null; cert_sha256: string | null };
  result: IdentityComparisonPayload | { status: string; best_match: IdentityComparisonPayload; comparisons: IdentityComparisonPayload[]; note: string };
}> {
  const { data } = await apiClient.post('/identity/compare', payload);
  return data;
}

export async function createComparison(payload: {
  analysis_a_id: string;
  analysis_b_id: string;
  label?: string;
}): Promise<{ id: string; label: string; is_demo: boolean; created_at: string; diff: ComparisonDiffPayload }> {
  const { data } = await apiClient.post('/comparisons', payload);
  return data;
}

export async function fetchComparisons(): Promise<{ total: number; items: SavedComparisonSummary[] }> {
  const { data } = await apiClient.get('/comparisons');
  return data;
}

export async function fetchComparisonById(
  comparisonId: string
): Promise<{ id: string; label: string; is_demo: boolean; created_at: string; diff: ComparisonDiffPayload }> {
  const { data } = await apiClient.get(`/comparisons/${comparisonId}`);
  return data;
}

export async function deleteComparison(comparisonId: string): Promise<void> {
  await apiClient.delete(`/comparisons/${comparisonId}`);
}

export async function fetchTimelinePackages(): Promise<{
  total: number;
  items: TimelinePackageSummary[];
  note: string;
}> {
  const { data } = await apiClient.get('/timeline');
  return data;
}

export async function fetchPackageTimeline(packageName: string): Promise<TimelinePackageDetail> {
  const { data } = await apiClient.get(`/timeline/${encodeURIComponent(packageName)}`);
  return data;
}

export function getReportPdfUrl(analysisId: string): string {
  const base = (import.meta.env.VITE_API_BASE_URL ?? '/api/v1').replace(/\/$/, '');
  return `${base}/reports/${analysisId}/pdf`;
}

export interface AuthUser {
  id: string;
  email: string;
  display_name: string;
  role: string;
}

export interface AuthSessionResponse {
  authenticated: boolean;
  user: AuthUser | null;
}

export async function fetchCurrentUser(): Promise<AuthSessionResponse> {
  const { data } = await apiClient.get('/auth/me');
  return data;
}

export async function fetchAuthCapabilities(): Promise<{ password_reset_enabled: boolean }> {
  const { data } = await apiClient.get('/auth/capabilities');
  return data;
}

export async function loginUser(payload: { email: string; password: string }): Promise<AuthSessionResponse> {
  const { data } = await apiClient.post('/auth/login', payload);
  return data;
}

export async function registerUser(payload: {
  email: string;
  display_name: string;
  password: string;
}): Promise<AuthSessionResponse> {
  const { data } = await apiClient.post('/auth/register', payload);
  return data;
}

export async function logoutUser(): Promise<AuthSessionResponse> {
  const { data } = await apiClient.post('/auth/logout');
  return data;
}

export async function changePassword(payload: {
  current_password: string;
  new_password: string;
}): Promise<{ updated: boolean; message: string }> {
  const { data } = await apiClient.post('/auth/password/change', payload);
  return data;
}

export async function requestPasswordReset(
  email: string
): Promise<{ requested: boolean; email_delivery_configured: boolean; message: string }> {
  const { data } = await apiClient.post('/auth/password/reset-request', { email });
  return data;
}

export async function confirmPasswordReset(payload: {
  token: string;
  new_password: string;
}): Promise<{ reset: boolean; message: string }> {
  const { data } = await apiClient.post('/auth/password/reset-confirm', payload);
  return data;
}

export async function deleteAccount(
  password: string
): Promise<{ deleted: boolean; message: string }> {
  const { data } = await apiClient.delete('/auth/account', { data: { password } });
  return data;
}

export interface WatchlistEntry {
  id: string;
  application_id: string;
  app_name: string;
  package_name: string;
  is_demo: boolean;
  notify_on_permission_change: boolean;
  created_at: string;
}

export async function fetchWatchlists(): Promise<{ total: number; items: WatchlistEntry[] }> {
  const { data } = await apiClient.get('/watchlists');
  return data;
}

export async function addWatchlistEntry(applicationId: string): Promise<{ id: string }> {
  const { data } = await apiClient.post('/watchlists', { application_id: applicationId });
  return data;
}

export async function deleteWatchlistEntry(watchlistId: string): Promise<void> {
  await apiClient.delete(`/watchlists/${watchlistId}`);
}

export interface AssistantResponse {
  analysis_id: string;
  app_label: string;
  is_demo: boolean;
  mode: string;
  mode_label: string;
  question: string;
  answer: string;
  citations: string[];
  uncertainty_note: string;
  suggested_questions: string[];
}

export async function fetchAssistantSuggestions(): Promise<{ questions: string[] }> {
  const { data } = await apiClient.get('/assistant/suggestions');
  return data;
}

export async function askPrivacyLens(payload: {
  analysis_id: string;
  question: string;
}): Promise<AssistantResponse> {
  const { data } = await apiClient.post('/assistant/ask', payload);
  return data;
}
