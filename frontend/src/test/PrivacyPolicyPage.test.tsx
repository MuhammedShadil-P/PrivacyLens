import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { PrivacyPolicyPage } from '@/pages/PrivacyPolicyPage';

describe('PrivacyPolicyPage', () => {
  it('explains stored data, auto APK deletion, expiry, and user privacy controls', () => {
    render(
      <MemoryRouter>
        <PrivacyPolicyPage />
      </MemoryRouter>
    );

    expect(screen.getByText(/What PrivacyLens Stores/i)).toBeInTheDocument();
    expect(screen.getByText(/Automatically removed/i)).toBeInTheDocument();
    expect(screen.getByText(/January 25, 2027/i)).toBeInTheDocument();
    expect(screen.getByText(/strictly scoped to your account or guest session/i)).toBeInTheDocument();
    expect(screen.getByText(/Your controls & deletion/i)).toBeInTheDocument();
  });
});
