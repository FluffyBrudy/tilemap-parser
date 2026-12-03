import type { ReactNode } from "react";

export type PageKind =
  | "Tutorial"
  | "Guide"
  | "Reference"
  | "Explanation"
  | "Release";

const KIND_STYLES: Record<PageKind, { border: string; text: string; bg: string }> = {
  Tutorial: {
    border: "border-teal",
    text: "text-teal",
    bg: "bg-[#092222]",
  },
  Guide: {
    border: "border-blue",
    text: "text-blue",
    bg: "bg-[#0f1b2b]",
  },
  Reference: {
    border: "border-purple",
    text: "text-purple",
    bg: "bg-[#1c1228]",
  },
  Explanation: {
    border: "border-amber",
    text: "text-amber",
    bg: "bg-[#251a08]",
  },
  Release: {
    border: "border-red",
    text: "text-red",
    bg: "bg-[#250d14]",
  },
};

type Props = {
  kind: PageKind;
  requires?: string;
  prereqs?: ReactNode;
  scope?: string;
  since?: string;
};

export default function PageMeta({
  kind,
  requires = "6.1.0+",
  prereqs,
  scope,
  since,
}: Props) {
  const k = KIND_STYLES[kind] ?? KIND_STYLES.Guide;

  return (
    <div className="my-4 flex flex-wrap items-center gap-2 border-b-2 border-line-2 pb-4 font-mono text-[12px]">
      <span
        className={`border-2 ${k.border} ${k.bg} px-2 py-0.5 font-pixel text-[8px] uppercase tracking-wider ${k.text}`}
      >
        KIND: {kind}
      </span>
      <span className="border-2 border-line-2 bg-raise px-2 py-0.5 font-pixel text-[8px] text-amber">
        VERSION: {requires}
      </span>
      {since && (
        <span className="border-2 border-line-2 bg-panel px-2 py-0.5 font-pixel text-[8px] text-mute">
          SINCE: {since}
        </span>
      )}
      {prereqs && (
        <span className="text-mute">
          <strong className="text-text">Prerequisites:</strong> {prereqs}
        </span>
      )}
      {scope && (
        <span className="w-full text-mute">
          <strong className="text-text">Scope:</strong> {scope}
        </span>
      )}
    </div>
  );
}
