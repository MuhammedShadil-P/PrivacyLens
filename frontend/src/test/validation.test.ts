import { describe, expect, it } from 'vitest';
import { playUrlSchema, validateApkFileClient } from '@/schemas/validation';

describe('playUrlSchema', () => {
  it('accepts a valid Google Play app URL', () => {
    const result = playUrlSchema.safeParse({
      url: 'https://play.google.com/store/apps/details?id=com.demo.weatherflow',
    });
    expect(result.success).toBe(true);
  });

  it('rejects non-Play URLs', () => {
    const result = playUrlSchema.safeParse({ url: 'https://example.com/app' });
    expect(result.success).toBe(false);
  });
});

describe('validateApkFileClient', () => {
  it('rejects non-apk extensions', () => {
    const file = new File(['abc'], 'archive.zip', { type: 'application/zip' });
    expect(validateApkFileClient(file)).toMatch(/\.apk/i);
  });

  it('rejects empty apk files', () => {
    const file = new File([], 'empty.apk', { type: 'application/vnd.android.package-archive' });
    expect(validateApkFileClient(file)).toMatch(/empty/i);
  });

  it('accepts valid apk file within size limit', () => {
    const file = new File(['PK\x03\x04test'], 'sample.apk', {
      type: 'application/vnd.android.package-archive',
    });
    expect(validateApkFileClient(file, 10)).toBeNull();
  });
});
