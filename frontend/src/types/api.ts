export type ThemeMode = 'light' | 'dark' | 'system';

export interface DatabaseStatus {
  status: string;
  error_type: string | null;
}

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  phase: string;
  environment: string;
  analysis_engine_available: boolean;
  analysis_engine_note: string;
  database: DatabaseStatus;
  uptime_seconds: number;
  timestamp: string;
}

export interface ApplicationSummary {
  id: string;
  package_name: string;
  name: string;
  developer_name: string;
  category: string;
  description: string | null;
  play_store_url: string | null;
  icon_accent: string;
  latest_version_name: string | null;
  latest_version_code: number | null;
  is_demo: boolean;
  data_origin: string;
  created_at: string;
}

export interface ApplicationListResponse {
  items: ApplicationSummary[];
  total: number;
  demo_notice: string;
}

export interface PlayUrlInspectResponse {
  valid_url: boolean;
  package_name: string | null;
  matched_application: ApplicationSummary | null;
  binary_available: boolean;
  explanation: string;
}

export interface DeclaredPermission {
  id: string;
  permission_name: string;
  category: string;
  protection_level: string;
  plain_explanation: string;
  is_sensitive: boolean;
}

export interface RiskAssessment {
  score: number;
  risk_level: string;
  methodology_version: string;
  rationale: string;
  is_demo: boolean;
}

export interface SDKDetection {
  id: string;
  sdk_name: string;
  sdk_category: string;
  vendor: string | null;
  privacy_note: string;
  confidence: string;
}

export interface VersionHistoryItem {
  id: string;
  version_name: string;
  version_code: number | null;
  released_note: string | null;
  permissions_count: number;
  risk_score: number | null;
  is_demo: boolean;
}

export interface AnalysisSummary {
  id: string;
  status: string;
  status_message: string | null;
  engine_version: string;
  is_demo: boolean;
  created_at: string;
  completed_at: string | null;
  application: ApplicationSummary | null;
  report_title: string | null;
  total_permissions: number;
  sensitive_permissions: number;
  detected_sdks_count: number;
  risk_score: number | null;
  risk_level: string | null;
}

export interface AnalysisListResponse {
  items: AnalysisSummary[];
  total: number;
  demo_notice: string;
}

export interface AnalysisDetailResponse {
  id: string;
  status: string;
  status_message: string | null;
  engine_version: string;
  is_demo: boolean;
  created_at: string;
  completed_at: string | null;
  application: ApplicationSummary | null;
  report_title: string | null;
  version_name: string | null;
  min_sdk: number | null;
  target_sdk: number | null;
  summary: string | null;
  disclaimer: string;
  total_permissions: number;
  sensitive_permissions: number;
  detected_sdks_count: number;
  risk_assessment: RiskAssessment | null;
  permissions: DeclaredPermission[];
  sdks: SDKDetection[];
  version_history: VersionHistoryItem[];
}

export interface APKUploadItem {
  id: string;
  original_filename: string;
  file_size_bytes: number;
  sha256_hash: string;
  validation_status: string;
  validation_notes: string | null;
  analysis_job_id: string | null;
  analysis_status: string;
  analysis_note: string;
  created_at: string;
}

export interface APKUploadListResponse {
  items: APKUploadItem[];
  total: number;
}

export interface SettingsResponse {
  app_name: string;
  version: string;
  phase: string;
  environment: string;
  theme_mode: ThemeMode;
  demo_mode_enabled: boolean;
  notifications_enabled: boolean;
  max_upload_size_mb: number;
  allowed_extensions: string[];
  analysis_engine_status: string;
  analysis_engine_message: string;
}
