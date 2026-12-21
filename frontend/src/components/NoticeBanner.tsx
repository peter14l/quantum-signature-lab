import type { ReactNode } from 'react';

export function NoticeBanner() {
  return (
    <aside className="disclaimer-banner" role="note" aria-label="Simulation disclaimer">
      <span className="badge badge--warn">[SIMULATOR]</span>
      <div>
        <strong>Research &amp; Educational Simulator:</strong>{' '}
        This workbench models quantum-state operations and Quantum Digital Signature (QDS)
        protocol behaviour under explicit idealizations. Empirical Monte Carlo rates are{' '}
        <strong>not</strong> a formal security proof, and this software is{' '}
        <strong>not</strong> a production cryptographic library.
      </div>
    </aside>
  );
}

export type BadgeKind = 'pass' | 'fail' | 'warn' | 'info';

const BADGE_LABEL: Record<BadgeKind, string> = {
  pass: '[PASS]',
  fail: '[FAIL]',
  warn: '[WARN]',
  info: '[INFO]',
};

export function StatusBadge({ kind, label }: { kind: BadgeKind; label?: string }) {
  return (
    <span className={`badge badge--${kind}`}>
      {label ?? BADGE_LABEL[kind]}
    </span>
  );
}

export function StateNotice({
  variant,
  title,
  children,
}: {
  variant: 'empty' | 'loading' | 'error';
  title: string;
  children?: ReactNode;
}) {
  const badgeKind: BadgeKind =
    variant === 'error' ? 'fail' : variant === 'loading' ? 'info' : 'warn';
  const badgeText =
    variant === 'error' ? '[ERROR]' : variant === 'loading' ? '[RUNNING]' : '[EMPTY]';

  return (
    <div
      className={`state-notice state-notice--${variant}`}
      role={variant === 'error' ? 'alert' : 'status'}
      aria-live={variant === 'loading' ? 'polite' : undefined}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: children ? '6px' : 0 }}>
        <StatusBadge kind={badgeKind} label={badgeText} />
        <strong>{title}</strong>
      </div>
      {children && <div>{children}</div>}
    </div>
  );
}
