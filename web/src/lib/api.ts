import { env } from "@/lib/env";

export interface ToolCall {
  tool: string;
  arguments: Record<string, unknown>;
  status: string;
  result: string;
}

export interface ChatResponse {
  conversation_id: string;
  reply: string;
  tool_calls: ToolCall[];
  sources: string[];
}

export interface Me {
  username: string;
  name: string;
  email: string;
  customer_id: string;
  roles: string[];
}

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

async function request<T>(token: string, path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${env.apiBaseUrl}/api/v1${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = (await res.json()) as { detail?: unknown };
      if (typeof body.detail === "string") detail = body.detail;
    } catch {
      /* not JSON */
    }
    throw new ApiError(res.status, detail);
  }
  return (await res.json()) as T;
}

export const api = {
  me: (token: string) => request<Me>(token, "/me"),
  chat: (token: string, message: string, conversationId: string | null) =>
    request<ChatResponse>(token, "/chat", {
      method: "POST",
      body: JSON.stringify({ message, conversation_id: conversationId }),
    }),
};
