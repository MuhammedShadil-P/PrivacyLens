import { apiClient } from '@/services/apiClient';
import type {
  APKUploadItem,
  APKUploadListResponse,
  AnalysisDetailResponse,
  AnalysisListResponse,
  AnalysisStatusResponse,
  ApplicationListResponse,
  ExperienceMode,
  HealthResponse,
  PermissionCatalogResponse,
  PlayUrlInspectResponse,
  SettingsResponse,
  ThemeMode,
} from '@/types/api';

export async function fetchHealth(): Promise<HealthResponse> {
  const { data } = await apiClient.get<HealthResponse>('/health');
  return data;
}

export async function fetchApps(params?: {
  q?: string;
  category?: string;
  include_demo?: boolean;
}): Promise<ApplicationListResponse> {
  const { data } = await apiClient.get<ApplicationListResponse>('/apps', { params });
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
