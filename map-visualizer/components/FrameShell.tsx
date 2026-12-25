"use client";

import type { ReactNode } from "react";

interface FrameShellProps {
  title: string;
  children: ReactNode;
  onBack?: () => void;
  backLabel?: string;
}

export function FrameShell({
  title,
  children,
  onBack,
  backLabel = "Back",
}: FrameShellProps) {
  return (
    <main className="flex h-full items-center justify-center p-6">
      <section className="max-h-full w-full max-w-2xl overflow-y-auto rounded border border-zinc-700 bg-zinc-900/95 p-6 shadow-2xl shadow-black/40 sm:p-8">
        <div className="flex items-start justify-between gap-4">
          <h1 className="text-xl font-semibold tracking-tight text-zinc-100">
            {title}
          </h1>
          {onBack ? (
            <button
              type="button"
              onClick={onBack}
              className="rounded border border-zinc-600 bg-zinc-800 px-3 py-1 text-sm text-zinc-200 hover:bg-zinc-700"
            >
              {backLabel}
            </button>
          ) : null}
        </div>
        <div className="mt-4">{children}</div>
      </section>
    </main>
  );
}

export function FrameButton({
  children,
  onClick,
  disabled,
  primary,
}: {
  children: ReactNode;
  onClick?: () => void;
  disabled?: boolean;
  primary?: boolean;
}) {
  return (
    <button
      type="button"
      disabled={disabled}
      onClick={onClick}
      className={`w-full rounded border px-4 py-2 text-left text-sm font-medium disabled:opacity-40 ${
        primary
          ? "border-zinc-500 bg-zinc-800 text-zinc-100 hover:bg-zinc-700"
          : "border-zinc-700 bg-zinc-950 text-zinc-200 hover:bg-zinc-800"
      }`}
    >
      {children}
    </button>
  );
}
