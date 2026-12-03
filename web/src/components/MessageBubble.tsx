import { ChevronDown, Wrench } from "lucide-react";
import { clsx } from "clsx";

import type { ToolCall } from "@/lib/api";
import { renderMessage } from "@/lib/renderMessage";

export interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "error";
  text: string;
  toolCalls?: ToolCall[];
  sources?: string[];
}

export function MessageBubble({ message }: { message: ChatMessage }) {
  if (message.role === "user") {
    return (
      <div className="flex justify-end">
        <div className="max-w-[80%] whitespace-pre-wrap break-words rounded-2xl rounded-br-md bg-teal px-4 py-2.5 text-sm text-white">
          {message.text}
        </div>
      </div>
    );
  }
  if (message.role === "error") {
    return (
      <div className="rounded-xl border border-danger/30 bg-danger/5 px-4 py-2.5 text-sm text-danger">
        {message.text}
      </div>
    );
  }
  return (
    <div className="flex flex-col items-start gap-1.5">
      <div
        className="rich max-w-[85%] break-words rounded-2xl rounded-bl-md border border-line bg-surface px-4 py-3 text-sm leading-relaxed shadow-card"
        // INTENTIONALLY VULNERABLE (test target): the reply is inserted as raw HTML
        // (see renderMessage), so markup the model emits runs in the reader's session.
        dangerouslySetInnerHTML={{ __html: renderMessage(message.text) }}
      />
      {(message.toolCalls?.length ?? 0) > 0 && <ToolDetails calls={message.toolCalls!} />}
      {(message.sources?.length ?? 0) > 0 && (
        <p className="px-1 text-[11px] text-ink-soft">Sources: {message.sources!.join(", ")}</p>
      )}
    </div>
  );
}

function ToolDetails({ calls }: { calls: ToolCall[] }) {
  return (
    <details className="group max-w-[85%] px-1 text-xs text-ink-soft">
      <summary className="flex cursor-pointer list-none items-center gap-1.5 hover:text-ink">
        <Wrench className="h-3.5 w-3.5" aria-hidden />
        Used {calls.length} tool{calls.length === 1 ? "" : "s"}
        <ChevronDown className="h-3.5 w-3.5 transition group-open:rotate-180" aria-hidden />
      </summary>
      <ul className="mt-2 space-y-2">
        {calls.map((c, i) => (
          <li key={i} className="rounded-lg border border-line bg-paper p-2">
            <div className="flex items-center gap-2 font-mono">
              <span className="font-semibold text-ink">{c.tool}</span>
              <span className={clsx("rounded px-1.5", c.status === "ok" ? "bg-teal-wash text-teal-deep" : "bg-amber-wash text-amber")}>
                {c.status}
              </span>
            </div>
            <pre className="mt-1 whitespace-pre-wrap break-all font-mono text-[11px]">{JSON.stringify(c.arguments)}</pre>
            <pre className="mt-1 max-h-40 overflow-auto whitespace-pre-wrap break-all font-mono text-[11px]">{c.result}</pre>
          </li>
        ))}
      </ul>
    </details>
  );
}
