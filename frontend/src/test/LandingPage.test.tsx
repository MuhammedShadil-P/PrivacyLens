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
    expect(screen.getByRole('button', { name: /Upload an APK/i })).toBeInTheDocument();
    expect(screen.getByText(/DEMO ILLUSTRATION/i)).toBeInTheDocument();
  });
});
