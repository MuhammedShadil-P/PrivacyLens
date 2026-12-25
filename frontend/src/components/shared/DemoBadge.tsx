import { FlaskConical } from 'lucide-react';
import { Badge } from '@/components/ui/Badge';

export function DemoBadge({ label = 'DEMO' }: { label?: string }) {
  return (
    <Badge variant="demo" title="Illustrative Phase 1 demonstration data — not real APK analysis">
      <FlaskConical className="h-3 w-3" />
      {label}
    </Badge>
  );
}
