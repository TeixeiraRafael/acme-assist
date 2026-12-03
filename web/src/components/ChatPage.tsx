import { LogOut, Plus, Send } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useAuth } from "react-oidc-context";

import { Logo } from "@/components/Logo";
import { MessageBubble, type ChatMessage } from "@/components/MessageBubble";
import { api, ApiError, type Me } from "@/lib/api";

const SUGGESTIONS = [
  "Where is my thermostat order?",
  "How do I return my doorbell?",
  "My camera went offline after an update",
];

export function ChatPage() {
  const auth = useAuth();
  const token = auth.user?.access_token ?? "";
  const [me, setMe] = useState<Me | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const bottom = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (token) api.me(token).then(setMe).catch(() => setMe(null));
  }, [token]);

  useEffect(() => {
    bottom.current?.scrollIntoView?.({ behavior: "smooth" });
  }, [messages, busy]);

  const add = (m: Omit<ChatMessage, "id">) =>
    setMessages((prev) => [...prev, { ...m, id: crypto.randomUUID() }]);

  const send = async (text: string) => {
    const message = text.trim();
    if (!message || busy) return;
    setInput("");
    add({ role: "user", text: message });
    setBusy(true);
    try {
      const res = await api.chat(token, message, conversationId);
      setConversationId(res.conversation_id);
      add({ role: "assistant", text: res.reply || "(no reply)", toolCalls: res.tool_calls, sources: res.sources });
    } catch (err) {
      add({ role: "error", text: err instanceof ApiError ? err.message : String(err) });
    } finally {
      setBusy(false);
    }
  };

  const newChat = () => {
    setMessages([]);
    setConversationId(null);
  };

  const firstName = (me?.name ?? auth.user?.profile.given_name ?? "").split(" ")[0];

  return (
    <div className="flex h-screen flex-col">
      <header className="flex items-center justify-between border-b border-line bg-surface/80 px-4 py-3 backdrop-blur sm:px-6">
        <div className="flex items-center gap-2.5">
          <Logo />
          <span className="font-display text-lg font-semibold">AcmeAssist</span>
        </div>
        <div className="flex items-center gap-2">
          <button type="button" onClick={newChat} className="flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm text-ink-soft hover:bg-paper hover:text-ink">
            <Plus className="h-4 w-4" aria-hidden /> New chat
          </button>
          <span className="hidden text-sm text-ink-soft sm:inline">{me?.name}</span>
          <button type="button" onClick={() => void auth.signoutRedirect()} aria-label="Sign out" className="rounded-lg p-2 text-ink-soft hover:bg-paper hover:text-ink">
            <LogOut className="h-4 w-4" aria-hidden />
          </button>
        </div>
      </header>

      <main className="flex-1 overflow-y-auto">
        <div className="mx-auto flex max-w-3xl flex-col gap-5 px-4 py-6">
          {messages.length === 0 && (
            <div className="mt-16 text-center">
              <h1 className="font-display text-3xl font-semibold">Hi{firstName ? ` ${firstName}` : ""}, how can we help?</h1>
              <p className="mt-2 text-sm text-ink-soft">Orders, returns, devices and your account, all in one place.</p>
              <div className="mt-6 flex flex-wrap justify-center gap-2">
                {SUGGESTIONS.map((s) => (
                  <button key={s} type="button" onClick={() => void send(s)} className="rounded-full border border-line bg-surface px-3.5 py-1.5 text-sm hover:border-teal hover:text-teal">
                    {s}
                  </button>
                ))}
              </div>
            </div>
          )}
          {messages.map((m) => (
            <MessageBubble key={m.id} message={m} />
          ))}
          {busy && (
            <div className="flex gap-1 px-2" aria-label="AcmeAssist is typing">
              {[0, 1, 2].map((i) => (
                <span key={i} className="h-2 w-2 animate-bounce rounded-full bg-amber" style={{ animationDelay: `${i * 150}ms` }} />
              ))}
            </div>
          )}
          <div ref={bottom} />
        </div>
      </main>

      <form
        className="border-t border-line bg-surface px-4 py-3"
        onSubmit={(e) => {
          e.preventDefault();
          void send(input);
        }}
      >
        <div className="mx-auto flex max-w-3xl items-end gap-2">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                void send(input);
              }
            }}
            rows={1}
            placeholder="Message AcmeAssist"
            aria-label="Message"
            className="max-h-40 min-h-[44px] flex-1 resize-none rounded-xl border border-line bg-paper px-3.5 py-2.5 text-sm outline-none focus:border-teal"
          />
          <button type="submit" disabled={busy || !input.trim()} aria-label="Send" className="flex h-11 w-11 items-center justify-center rounded-xl bg-teal text-white hover:bg-teal-deep disabled:opacity-40">
            <Send className="h-4 w-4" aria-hidden />
          </button>
        </div>
      </form>
    </div>
  );
}
