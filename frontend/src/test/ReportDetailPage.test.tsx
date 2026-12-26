import { render, screen } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { ExperienceModeProvider } from '@/hooks/useExperienceMode';
import { ReportDetailPage } from '@/pages/ReportDetailPage';
import * as api from '@/services/privacylensApi';

vi.mock('@/services/privacylensApi', async () => {
  const actual = await vi.importActual<typeof import('@/services/privacylensApi')>(
    '@/services/privacylensApi'
  );
  return {
    ...actual,
    fetchAnalysisDetail: vi.fn(),
  };
});

describe('ReportDetailPage (Phase 2 real static report)', () => {
  it('renders real metadata, permissions, components, certificates, and limitations', async () => {
    vi.mocked(api.fetchAnalysisDetail).mockResolvedValueOnce({
      id: 'real-job-1',
      apk_file_id: 'apk-1',
      original_filename: 'SyntheticApp.apk',
      status: 'completed',
      progress_pct: 100,
      current_step: 'Finished',
      status_message: 'Static extraction completed',
      error_code: null,
      error_message: null,
      engine_version: 'androguard-phase2',
      worker_id: 'worker-test',
      duration_ms: 340,
      retry_count: 0,
      is_demo: false,
      created_at: '2026-12-26T00:00:00Z',
      started_at: '2026-12-26T00:00:01Z',
      completed_at: '2026-12-26T00:00:02Z',
      application: null,
      report_title: 'Synthetic Test App — Static APK Analysis Report',
      package_name: 'org.privacylens.synthetic.testapp',
      app_label: 'Synthetic Test App',
      version_name: '2.3.0',
      version_code: 42,
      min_sdk: 24,
      target_sdk: 34,
      max_sdk: null,
      compile_sdk: 34,
      platform_build_version: '14',
      sha256_hash: 'a'.repeat(64),
      file_size_bytes: 2048,
      manifest_present: true,
      summary: 'Static extraction completed: 1 declared permission(s).',
      disclaimer: 'REAL STATIC ANALYSIS (Phase 2)',
      total_permissions: 1,
      sensitive_permissions: null,
      total_components: 1,
      total_certificates: 1,
      detected_sdks_count: 0,
      metadata_fields: [
        {
          key: 'package_name',
          label: 'Package Name',
          value: 'org.privacylens.synthetic.testapp',
          status: 'extracted',
          source: 'AndroidManifest.xml (@package)',
          note: null,
        },
        {
          key: 'max_sdk',
          label: 'Maximum SDK',
          value: null,
          status: 'unavailable',
          source: 'AndroidManifest.xml',
          note: 'Optional',
        },
      ],
      application_flags: { debuggable: false },
      application_metadata: [],
      signing_summary: {
        status: 'complete',
        schemes_present: { v1: false, v2: true, v3: false, v3_1: false },
        notes: [],
      },
      extraction_status: { validation: 'complete', manifest: 'complete', certificates: 'complete' },
      limitations: ['Static analysis only; APKs are never executed.'],
      intelligence: null,
      dex_summary: null,
      identity: null,
      code_evidence: [],
      risk_assessment: null,
      permissions: [
        {
          id: 'p1',
          permission_name: 'android.permission.INTERNET',
          category: null,
          protection_level: null,
          plain_explanation: null,
          is_sensitive: null,
          sensitivity_tier: null,
          purpose_match_status: null,
          purpose_reasoning: null,
          purpose_confidence: null,
          source: 'AndroidManifest.xml',
          source_element: 'uses-permission',
          occurrence_count: 2,
          max_sdk_version: null,
          extraction_status: 'extracted',
        },
      ],
      components: [
        {
          id: 'c1',
          component_type: 'activity',
          name: 'org.privacylens.synthetic.testapp.MainActivity',
          exported_status: 'true',
          permission: null,
          intent_filters: [{ actions: ['android.intent.action.MAIN'], categories: [], data_schemes: [] }],
          source: 'AndroidManifest.xml',
        },
      ],
      certificates: [
        {
          id: 'cert1',
          status: 'extracted',
          subject: 'Common Name: Synthetic Dev',
          issuer: 'Common Name: Synthetic Dev',
          serial_number: '0x1',
          valid_from: '2026-01-01T00:00:00+00:00',
          valid_until: '2030-01-01T00:00:00+00:00',
          sha256_fingerprint: 'b'.repeat(64),
          sha1_fingerprint: 'c'.repeat(40),
          signature_algorithm: 'sha256_rsa',
          signature_schemes: ['v2'],
          notes: 'Presence of a certificate does NOT prove trustworthiness.',
          source: 'APK Signature Scheme v2',
        },
      ],
      sdks: [],
      version_history: [],
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <ExperienceModeProvider>
          <MemoryRouter initialEntries={['/reports/real-job-1']}>
            <Routes>
              <Route path="/reports/:analysisId" element={<ReportDetailPage />} />
            </Routes>
          </MemoryRouter>
        </ExperienceModeProvider>
      </QueryClientProvider>
    );

    expect(await screen.findByText(/REAL STATIC · completed/i)).toBeInTheDocument();
    expect(screen.getByText('android.permission.INTERNET')).toBeInTheDocument();
    expect(screen.getByText(/×2 declared/i)).toBeInTheDocument();
    expect(screen.getByText(/MainActivity/i)).toBeInTheDocument();
    expect(screen.getAllByText(/Common Name: Synthetic Dev/i)).toHaveLength(2);
    expect(screen.getByText(/Static analysis only; APKs are never executed/i)).toBeInTheDocument();
  });
});
