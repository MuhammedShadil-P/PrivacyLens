export type ThemeMode = 'light' | 'dark' | 'system';
export type ExperienceMode = 'simple' | 'advanced';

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
  icon_url?: string | null;
  latest_version_name: string | null;
  latest_version_code: number | null;
  source_provider?: string | null;
  evidence_level?: string | null;
  permissions_status?: string | null;
  last_fetched_at?: string | null;
  is_demo: boolean;
  data_origin: string;
  created_at: string;
}

export interface AppSearchItem {
  id: string | null;
  package_name: string;
  name: string;
  developer_name: string;
  category: string;
  description: string | null;
  play_store_url: string | null;
  icon_accent: string;
  icon_url?: string | null;
  latest_version_name: string | null;
  source_provider: string;
  evidence_level: string;
  permissions_status?: string | null;
  is_demo: boolean;
  is_cached: boolean;
}

export interface ApplicationListResponse {
  items: AppSearchItem[];
  total: number;
  demo_notice: string;
  warning?: string | null;
  source_filter?: string;
  include_demo?: boolean;
}

export interface OpenAppResponse {
  application: ApplicationSummary;
  analysis_job_id: string;
  evidence_level: string;
  permissions_status: string;
  permissions_count: number;
  cache_status: string;
  message: string;
}

export interface PlayUrlInspectResponse {
  valid_url: boolean;
  package_name: string | null;
  matched_application: ApplicationSummary | null;
  binary_available: boolean;
  evidence_level?: string | null;
  permissions_status?: string | null;
  explanation: string;
}

export interface MetadataEvidenceField {
  key: string;
  label: string;
  value: string | number | boolean | null;
  status: string;
  source: string;
  note: string | null;
}

export interface IntentFilterItem {
  actions: string[];
  categories: string[];
  data_schemes: string[];
}

export interface APKComponentItem {
  id: string;
  component_type: 'activity' | 'service' | 'receiver' | 'provider' | string;
  name: string;
  exported_status: 'true' | 'false' | 'unknown' | string;
  permission: string | null;
  intent_filters: IntentFilterItem[];
  source: string;
}

export interface APKCertificateItem {
  id: string;
  status: 'extracted' | 'malformed' | 'unsupported' | 'missing' | string;
  subject: string | null;
  issuer: string | null;
  serial_number: string | null;
  valid_from: string | null;
  valid_until: string | null;
  sha256_fingerprint: string | null;
  sha1_fingerprint: string | null;
  signature_algorithm: string | null;
  signature_schemes: string[];
  notes: string | null;
  source: string;
}

export interface SigningSummary {
  status: string;
  schemes_present: Record<string, boolean | null>;
  notes: string[];
}

export interface DeclaredPermission {
  id: string;
  permission_name: string;
  category: string | null;
  protection_level: string | null;
  plain_explanation: string | null;
  is_sensitive: boolean | null;
  sensitivity_tier: string | null;
  purpose_match_status: string | null;
  purpose_reasoning: string | null;
  purpose_confidence: string | null;
  source: string;
  source_element: string | null;
  occurrence_count: number;
  max_sdk_version: number | null;
  extraction_status: string;
}

export interface RiskBreakdownFactor {
  factor: string;
  label: string;
  points: number;
  max_points: number;
  explanation: string;
}

export interface RelationshipFinding {
  id: string;
  title: string;
  permissions: string[];
  severity: string;
  explanation: string;
}

export interface RiskAssessment {
  score: number | null;
  risk_level: string;
  methodology_version: string;
  rationale: string;
  confidence_score: number | null;
  confidence_level: string | null;
  evidence_coverage_pct: number | null;
  breakdown: RiskBreakdownFactor[];
  relationships: RelationshipFinding[];
  missing_evidence: string[];
  is_demo: boolean;
}

export interface PermissionCatalogItem {
  permission_name: string;
  human_name: string;
  category: string;
  protection_level: string;
  sensitivity_tier: string;
  simple_description: string;
  technical_description: string;
  what_it_enables: string;
  legitimate_purposes: string[];
  privacy_implications: string;
  user_investigation_tips: string;
  doc_url: string | null;
  min_api_note: string | null;
  is_known: boolean;
}

export interface PermissionCatalogResponse {
  total: number;
  categories: string[];
  items: PermissionCatalogItem[];
  note: string;
}

export interface PrivacyIntelligencePayload {
  methodology_version: string;
  status: string;
  score: number | null;
  confidence_score: number;
  confidence_level: string;
  evidence_coverage_pct: number;
  scoring_note: string;
  breakdown: RiskBreakdownFactor[];
  relationships: RelationshipFinding[];
  enriched_permissions: Array<{
    permission_name: string;
    knowledge: PermissionCatalogItem;
    purpose_match: {
      permission_name: string;
      status: string;
      reasoning: string;
      evidence: string[];
      confidence: string;
      missing_information: string[];
      limitations: string;
    };
  }>;
  missing_evidence: string[];
  limitations: string[];
  explanations?: {
    simple: {
      summary: string;
      recommendations: string[];
      status_label: string;
    };
    advanced: {
      summary: string;
      methodology_version: string;
      missing_evidence: string[];
      limitations: string[];
    };
  };
}

export interface SDKDetection {
  id: string;
  sdk_name: string;
  sdk_category: string;
  vendor: string | null;
  privacy_note: string;
  confidence: string;
  matched_evidence?: string | null;
  doc_url?: string | null;
  source?: string | null;
}

export interface CodeEvidenceItem {
  id: string;
  category: string;
  api_signature: string;
  indicator_type: string;
  matched_class: string | null;
  dex_file: string | null;
  evidence_note: string;
  confidence: string;
  source: string;
}

export interface DexSummary {
  status: string;
  dex_count: number;
  total_dex_bytes: number;
  total_classes_seen: number;
  dex_files: Array<{
    filename: string;
    size_bytes: number;
    class_count: number | null;
    parser_mode: string;
    status: string;
    note?: string | null;
  }>;
  package_prefixes_count: number;
  code_evidence_count: number;
  notes: string[];
}

export interface IdentityFinding {
  code: string;
  label: string;
  severity: string;
  detail: string;
}

export interface IdentityComparisonPayload {
  status: string;
  reference_name: string | null;
  reference_package: string | null;
  name_similarity: number;
  package_similarity: number;
  package_matches: boolean | null;
  certificate_matches: boolean | null;
  findings: IdentityFinding[];
  uncertainty_note: string;
  confidence: string;
  reference_id?: string;
  is_demo?: boolean;
}

export interface IdentityAnalysisPayload {
  status: string;
  best_match: IdentityComparisonPayload;
  comparisons: IdentityComparisonPayload[];
  note: string;
}

export interface IdentityReferenceItem {
  id: string;
  package_name: string;
  display_name: string;
  developer_name: string | null;
  expected_cert_sha256: string | null;
  distribution_source: string;
  verification_status: string;
  notes: string | null;
  is_demo: boolean;
}

export interface SDKCatalogItem {
  sdk_id: string;
  sdk_name: string;
  category: string;
  vendor: string;
  prefixes: string[];
  purpose_note: string;
  doc_url: string;
}

export interface ComparisonDiffPayload {
  comparison_type: string;
  involves_demo: boolean;
  analysis_a: {
    id: string;
    label: string;
    package_name: string | null;
    version_name: string | null;
    is_demo: boolean;
    status: string;
    permissions_count: number;
    sdks_count: number;
    dex_evidence_count: number;
    score: number | null;
    risk_level: string | null;
    confidence_score: number | null;
  };
  analysis_b: {
    id: string;
    label: string;
    package_name: string | null;
    version_name: string | null;
    is_demo: boolean;
    status: string;
    permissions_count: number;
    sdks_count: number;
    dex_evidence_count: number;
    score: number | null;
    risk_level: string | null;
    confidence_score: number | null;
  };
  score_delta: number | null;
  confidence_delta: number | null;
  metadata_changes: Array<{
    key: string;
    label: string;
    a: string | number | null;
    b: string | number | null;
    changed: boolean;
  }>;
  permissions: { added: string[]; removed: string[]; unchanged: string[] };
  sdks: { added: string[]; removed: string[]; unchanged: string[] };
  code_evidence: { added: string[]; removed: string[]; unchanged: string[] };
  certificates: {
    status: string;
    fingerprints_a: string[];
    fingerprints_b: string[];
    note: string;
  };
  note: string;
}

export interface SavedComparisonSummary {
  id: string;
  label: string;
  analysis_a_id: string;
  analysis_b_id: string;
  is_demo: boolean;
  created_at: string;
  score_delta: number | null;
  added_permissions_count: number;
  removed_permissions_count: number;
}

export interface TimelinePackageSummary {
  package_name: string;
  app_label: string;
  is_demo: boolean;
  builds_count: number;
  demo_versions_count: number;
  latest_analyzed_at: string | null;
  latest_score: number | null;
}

export interface TimelinePackageDetail {
  package_name: string;
  app_label: string;
  is_demo: boolean;
  builds: Array<{
    analysis_id: string;
    analyzed_at: string;
    version_name: string | null;
    version_code: number | null;
    sha256_hash: string | null;
    permissions_count: number;
    risk_score: number | null;
    risk_level: string | null;
    is_demo: boolean;
    diff_from_previous: {
      added_permissions: string[];
      removed_permissions: string[];
      sha256_changed: boolean;
      certificate_changed: boolean;
    } | null;
  }>;
  demo_version_history: VersionHistoryItem[];
  note: string;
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

export interface AnalysisStatusResponse {
  id: string;
  apk_file_id: string | null;
  status: string;
  progress_pct: number;
  current_step: string | null;
  status_message: string | null;
  error_code: string | null;
  error_message: string | null;
  engine_version: string;
  worker_id: string | null;
  duration_ms: number | null;
  retry_count: number;
  is_demo: boolean;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface AnalysisSummary {
  id: string;
  apk_file_id: string | null;
  original_filename: string | null;
  package_name: string | null;
  app_label: string | null;
  status: string;
  progress_pct: number;
  current_step: string | null;
  status_message: string | null;
  error_code: string | null;
  engine_version: string;
  is_demo: boolean;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
  duration_ms: number | null;
  application: ApplicationSummary | null;
  report_title: string | null;
  total_permissions: number;
  sensitive_permissions: number | null;
  total_components: number;
  total_certificates: number;
  detected_sdks_count: number;
  evidence_level?: string | null;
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
  apk_file_id: string | null;
  apk_binary_deleted?: boolean;
  apk_binary_deleted_at?: string | null;
  original_filename: string | null;
  status: string;
  progress_pct: number;
  current_step: string | null;
  status_message: string | null;
  error_code: string | null;
  error_message: string | null;
  engine_version: string;
  worker_id: string | null;
  duration_ms: number | null;
  retry_count: number;
  is_demo: boolean;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
  application: ApplicationSummary | null;
  report_title: string | null;
  package_name: string | null;
  app_label: string | null;
  version_name: string | null;
  version_code: number | null;
  min_sdk: number | null;
  target_sdk: number | null;
  max_sdk: number | null;
  compile_sdk: number | null;
  platform_build_version: string | null;
  sha256_hash: string | null;
  file_size_bytes: number | null;
  manifest_present: boolean | null;
  summary: string | null;
  disclaimer: string;
  total_permissions: number;
  sensitive_permissions: number | null;
  total_components: number;
  total_certificates: number;
  detected_sdks_count: number;
  evidence_level?: string | null;
  metadata_fields: MetadataEvidenceField[];
  application_flags: Record<string, boolean | null>;
  application_metadata: Array<{ name: string; value: string }>;
  signing_summary: SigningSummary | null;
  extraction_status: Record<string, string>;
  limitations: string[];
  intelligence: PrivacyIntelligencePayload | null;
  dex_summary: DexSummary | null;
  identity: IdentityAnalysisPayload | null;
  risk_assessment: RiskAssessment | null;
  permissions: DeclaredPermission[];
  components: APKComponentItem[];
  certificates: APKCertificateItem[];
  code_evidence: CodeEvidenceItem[];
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
  binary_deleted?: boolean;
  binary_deleted_at?: string | null;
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
  experience_mode: ExperienceMode;
  demo_mode_enabled: boolean;
  notifications_enabled: boolean;
  max_upload_size_mb: number;
  allowed_extensions: string[];
  queue_backend: string;
  analysis_engine_status: string;
  analysis_engine_message: string;
}
