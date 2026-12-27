import type { FieldErrors, FieldValues, Resolver } from 'react-hook-form';
import { z } from 'zod';

export const DEFAULT_MAX_UPLOAD_MB = 100;

export function createZodResolver<T extends FieldValues>(schema: z.ZodType<T>): Resolver<T> {
  return async (values) => {
    const result = schema.safeParse(values);
    if (result.success) {
      return { values: result.data, errors: {} };
    }
    const errors: Record<string, { type: string; message: string }> = {};
    for (const issue of result.error.issues) {
      const key = String(issue.path[0] ?? 'root');
      if (!errors[key]) {
        errors[key] = { type: issue.code, message: issue.message };
      }
    }
    return { values: {}, errors: errors as FieldErrors<T> };
  };
}

export const appSearchSchema = z.object({
  query: z.string().trim().max(120, 'Search query must be 120 characters or fewer.'),
  category: z.string().default('All'),
});

export type AppSearchFormValues = z.infer<typeof appSearchSchema>;

export const playUrlSchema = z.object({
  url: z
    .string()
    .trim()
    .min(1, 'Paste a Google Play Store app URL.')
    .url('Please enter a valid URL starting with https://')
    .refine(
      (value) => {
        try {
          const parsed = new URL(value);
          return (
            (parsed.hostname === 'play.google.com' || parsed.hostname === 'www.play.google.com') &&
            parsed.pathname.startsWith('/store/apps/details') &&
            Boolean(parsed.searchParams.get('id'))
          );
        } catch {
          return false;
        }
      },
      {
        message:
          'Enter a Google Play details URL (e.g. https://play.google.com/store/apps/details?id=com.demo.weatherflow).',
      }
    ),
});

export type PlayUrlFormValues = z.infer<typeof playUrlSchema>;

export function validateApkFileClient(
  file: File,
  maxSizeMb: number = DEFAULT_MAX_UPLOAD_MB
): string | null {
  if (!file.name.toLowerCase().endsWith('.apk')) {
    return 'Unsupported file type. Only Android .apk files are accepted.';
  }
  if (file.size === 0) {
    return 'The selected file is empty (0 bytes).';
  }
  const maxBytes = maxSizeMb * 1024 * 1024;
  if (file.size > maxBytes) {
    return `File exceeds the ${maxSizeMb} MB upload limit.`;
  }
  return null;
}
