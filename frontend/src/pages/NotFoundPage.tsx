import { Link } from 'react-router-dom';
import { Button } from '@/components/ui/Button';

export function NotFoundPage() {
  return (
    <div className="flex min-h-[60vh] flex-col items-center justify-center px-4 text-center">
      <p className="font-mono text-sm font-semibold text-accent">404</p>
      <h1 className="mt-2 text-2xl font-semibold tracking-tight text-foreground">
        Page not found
      </h1>
      <p className="mt-2 max-w-md text-sm text-muted-foreground">
        The page you requested does not exist in PrivacyLens Phase 1.
      </p>
      <div className="mt-6 flex gap-3">
        <Link to="/">
          <Button variant="outline">Back to Home</Button>
        </Link>
        <Link to="/dashboard">
          <Button>Open Dashboard</Button>
        </Link>
      </div>
    </div>
  );
}
