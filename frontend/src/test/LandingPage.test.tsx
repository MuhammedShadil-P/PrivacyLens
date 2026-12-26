import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { LandingPage } from '@/pages/LandingPage';

describe('LandingPage', () => {
  it('renders PrivacyLens tagline and primary CTAs', () => {
    render(
      <MemoryRouter>
        <LandingPage />
      </MemoryRouter>
    );
    expect(screen.getByText(/Know what's inside/i)).toBeInTheDocument();
    expect(screen.getAllByRole('button', { name: /Analyze an APK/i }).length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText(/Upload APK/i)).toBeInTheDocument();
    expect(screen.getByText(/Search by App Name/i)).toBeInTheDocument();
    expect(screen.getByText(/Google Play URL/i)).toBeInTheDocument();
    expect(screen.getAllByText(/Simple Calculator/i).length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText(/Photo Editor/i).length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText(/Navigation Application/i).length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText(/DEMO ILLUSTRATION/i)).toBeInTheDocument();
  });
});
