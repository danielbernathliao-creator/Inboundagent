import type { ReactNode } from 'react';

interface LayoutProps {
  children: ReactNode;
  headerAction?: ReactNode;
}

export function Layout({ children, headerAction }: LayoutProps) {
  return (
    <div className="min-h-screen bg-gray-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white/80 backdrop-blur-sm">
        <div className="mx-auto flex max-w-7xl flex-col gap-4 px-6 py-6 lg:flex-row lg:items-center lg:justify-between">
          <div className="space-y-1">
            <p className="text-sm font-medium uppercase tracking-[0.2em] text-slate-500">Dashboard</p>
            <div>
              <h1 className="text-3xl font-semibold tracking-tight text-slate-950">Inbound Agent</h1>
              <p className="mt-1 max-w-2xl text-sm text-slate-600">
                Review processed inbound emails, triage by intent and priority, and refine suggested responses.
              </p>
            </div>
          </div>
          {headerAction ? <div className="flex shrink-0 items-center">{headerAction}</div> : null}
        </div>
      </header>
      <main className="mx-auto max-w-7xl px-6 py-8">{children}</main>
    </div>
  );
}
