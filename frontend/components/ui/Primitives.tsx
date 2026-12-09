"use client";

import React from "react";
import type { Citation, DocumentDetail } from "@/lib/api";

export function Card({
  eyebrow,
  title,
  action,
  children,
  className = "",
}: {
  eyebrow?: string;
  title?: string;
  action?: React.ReactNode;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <section
      className={`rounded-xl border border-neutral-200 bg-white p-6 ${className}`}
    >
      {(eyebrow || title || action) && (
        <div className="mb-5 flex flex-wrap items-start justify-between gap-4">
          <div>
            {eyebrow && (
              <p className="text-xs font-medium tracking-[0.12em] text-neutral-400 uppercase">
                {eyebrow}
              </p>
            )}
            {title && (
              <h2 className="mt-1 text-lg font-medium tracking-[-0.02em] text-neutral-950">
                {title}
              </h2>
            )}
          </div>
          {action}
        </div>
      )}
      {children}
    </section>
  );
}

type BadgeVariant = "verified" | "warning" | "danger" | "neutral" | "accent";

const BADGE_CLASSES: Record<BadgeVariant, string> = {
  verified: "border-emerald-200 bg-emerald-50/70 text-emerald-700",
  warning: "border-amber-200 bg-amber-50/70 text-amber-700",
  danger: "border-rose-200 bg-rose-50/70 text-rose-700",
  neutral: "border-neutral-200 bg-neutral-100 text-neutral-700",
  accent: "border-neutral-300 bg-white text-neutral-800",
};

export function Badge({
  children,
  variant = "neutral",
}: {
  children: React.ReactNode;
  variant?: BadgeVariant;
}) {
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-md border px-2.5 py-0.5 text-xs font-medium ${BADGE_CLASSES[variant]}`}
    >
      {children}
    </span>
  );
}

export function Stat({
  label,
  value,
  hint,
}: {
  label: string;
  value: string | number;
  hint?: string;
}) {
  return (
    <div className="rounded-xl border border-neutral-200 bg-white p-5">
      <p className="text-xs font-normal text-neutral-500">{label}</p>
      <p className="mt-1.5 text-3xl font-normal tracking-[-0.03em] text-neutral-950">
        {value}
      </p>
      {hint && <p className="mt-1 text-xs text-neutral-500">{hint}</p>}
    </div>
  );
}

export function ProbabilityGauge({
  probability,
  direction,
  horizonWeeks,
  resolvesOn,
}: {
  probability: number;
  direction: "up" | "down" | "neutral";
  horizonWeeks: number;
  resolvesOn: string;
}) {
  const pct = Math.round(probability * 100);
  const radius = 34;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (pct / 100) * circumference;
  const strokeColor =
    direction === "up"
      ? "#111111"
      : direction === "down"
      ? "#e11d48"
      : "#737373";

  return (
    <div className="flex items-center gap-4">
      <div className="relative h-20 w-20 shrink-0">
        <svg className="h-20 w-20 -rotate-90" viewBox="0 0 80 80">
          <circle
            cx="40"
            cy="40"
            r={radius}
            fill="none"
            stroke="#f0f0f0"
            strokeWidth="6"
          />
          <circle
            cx="40"
            cy="40"
            r={radius}
            fill="none"
            stroke={strokeColor}
            strokeWidth="6"
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            strokeLinecap="round"
          />
        </svg>
        <div className="absolute inset-0 flex items-center justify-center">
          <span className="font-mono text-base font-medium text-neutral-950">{pct}%</span>
        </div>
      </div>
      <div className="text-sm">
        <p className="font-medium tracking-[-0.01em] text-neutral-950">
          Beat NIFTY 50 ({direction})
        </p>
        <p className="mt-0.5 text-xs text-neutral-500">
          Horizon: {horizonWeeks} weeks · Resolves on {resolvesOn}
        </p>
      </div>
    </div>
  );
}

export function CitationChip({
  citation,
  index,
  onClick,
}: {
  citation: Citation;
  index?: number;
  onClick: (citation: Citation) => void;
}) {
  return (
    <button
      type="button"
      onClick={() => onClick(citation)}
      className="inline-flex items-center gap-1 rounded-md border border-neutral-200 bg-neutral-50 px-2.5 py-1 font-mono text-xs font-normal text-neutral-700 transition hover:border-neutral-400 hover:bg-neutral-100"
    >
      <span>{index !== undefined ? `[${index + 1}]` : ""}</span>
      <span>{citation.doc_id}</span>
      <span className="text-emerald-600" aria-hidden="true">✓</span>
    </button>
  );
}

export function EvidenceDrawer({
  citation,
  doc,
  loading,
  onClose,
}: {
  citation: Citation | null;
  doc: DocumentDetail | null;
  loading: boolean;
  onClose: () => void;
}) {
  if (!citation) return null;

  const text = doc?.text ?? citation.quote;
  const before = text.slice(0, citation.char_start);
  const match = text.slice(citation.char_start, citation.char_end);
  const after = text.slice(citation.char_end);

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-neutral-950/20 backdrop-blur-[2px]"
      role="dialog"
      aria-label="Verified evidence passage"
    >
      <div className="h-full w-full max-w-lg overflow-y-auto border-l border-neutral-200 bg-white p-6 shadow-xl">
        <div className="flex items-center justify-between border-b border-neutral-200 pb-4">
          <div>
            <Badge variant="verified">Machine-Verified Span ✓</Badge>
            <h3 className="mt-2 font-mono text-sm font-medium text-neutral-950">
              {citation.doc_id}
            </h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg border border-neutral-200 bg-white px-3 py-1.5 text-xs font-medium text-neutral-700 hover:bg-neutral-50"
          >
            Close
          </button>
        </div>
        {loading ? (
          <div className="mt-6 space-y-3">
            <div className="h-4 w-2/3 animate-pulse rounded bg-neutral-100" />
            <div className="h-24 w-full animate-pulse rounded bg-neutral-100" />
          </div>
        ) : (
          <div className="mt-5 space-y-4 text-sm">
            {doc && (
              <div className="space-y-1 text-xs text-neutral-500">
                <p>Source: <span className="font-medium text-neutral-800">{doc.source}</span></p>
                <p>As of: <span className="font-mono text-neutral-800">{doc.timestamp}</span></p>
                <p>
                  Span: <span className="font-mono text-neutral-800">chars {citation.char_start}–{citation.char_end}</span>
                </p>
              </div>
            )}
            <div className="rounded-xl border border-neutral-200 bg-neutral-50 p-4 leading-relaxed text-neutral-700">
              {before}
              <mark className="rounded bg-emerald-100 px-1 font-medium text-emerald-950">
                {match || citation.quote}
              </mark>
              {after}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export function Timeline({ steps }: { steps: string[] }) {
  return (
    <ol className="flex flex-wrap items-center gap-2">
      {steps.map((step, i) => (
        <li key={step} className="flex items-center gap-2 text-xs">
          <span className="inline-flex h-5 w-5 items-center justify-center rounded-full border border-neutral-200 bg-neutral-50 font-mono text-[11px] font-medium text-neutral-800">
            {i + 1}
          </span>
          <span className="text-neutral-700">{step}</span>
          {i < steps.length - 1 && <span className="text-neutral-300">→</span>}
        </li>
      ))}
    </ol>
  );
}

export function DiffRow({
  company,
  beforeProb,
  afterProb,
  beforeDir,
  afterDir,
}: {
  company: string;
  beforeProb: number;
  afterProb: number;
  beforeDir: string;
  afterDir: string;
}) {
  const deltaPct = Math.round((afterProb - beforeProb) * 100);
  const changed = deltaPct !== 0 || beforeDir !== afterDir;
  return (
    <div className="flex items-center justify-between rounded-lg border border-neutral-200 bg-neutral-50/70 px-4 py-3 text-sm">
      <span className="font-mono font-medium text-neutral-900">{company}</span>
      <div className="flex items-center gap-3">
        <span className="font-mono text-neutral-500">
          {Math.round(beforeProb * 100)}% ({beforeDir})
        </span>
        <span className="text-neutral-400">→</span>
        <span className={changed ? "font-mono font-medium text-neutral-950" : "font-mono text-neutral-600"}>
          {Math.round(afterProb * 100)}% ({afterDir})
        </span>
        <Badge variant={deltaPct > 0 ? "verified" : deltaPct < 0 ? "danger" : "neutral"}>
          {deltaPct > 0 ? `+${deltaPct}%` : `${deltaPct}%`}
        </Badge>
      </div>
    </div>
  );
}

export function Tooltip({
  term,
  explanation,
}: {
  term: string;
  explanation: string;
}) {
  return (
    <span className="group relative inline-flex cursor-help items-center gap-1 border-b border-dotted border-neutral-400 font-medium text-neutral-800">
      {term}
      <span className="pointer-events-none absolute bottom-full left-1/2 z-40 mb-2 hidden w-56 -translate-x-1/2 rounded-xl border border-neutral-200 bg-white p-3 text-xs font-normal text-neutral-600 shadow-lg group-hover:block">
        {explanation}
      </span>
    </span>
  );
}
