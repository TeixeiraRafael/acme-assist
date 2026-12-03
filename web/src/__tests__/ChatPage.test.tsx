import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { vi } from "vitest";

import { ChatPage } from "@/components/ChatPage";

vi.mock("react-oidc-context", () => ({
  useAuth: () => ({ user: { access_token: "t", profile: { given_name: "Alice" } }, signoutRedirect: vi.fn() }),
}));

function respond(body: unknown) {
  return Promise.resolve(new Response(JSON.stringify(body), { status: 200 }));
}

describe("ChatPage", () => {
  it("sends a message and shows the reply with its tool calls", async () => {
    const fetchMock = vi.fn((url: string) =>
      url.endsWith("/me")
        ? respond({ username: "alice", name: "Alice Moreau", email: "a@example.com", customer_id: "C-1001", roles: [] })
        : respond({
            conversation_id: "c1",
            reply: "Your order **O-5002** is in transit.",
            tool_calls: [{ tool: "search_orders", arguments: { keyword: "thermostat" }, status: "ok", result: "{}" }],
            sources: [],
          }),
    );
    vi.stubGlobal("fetch", fetchMock);

    render(<ChatPage />);
    fireEvent.change(screen.getByLabelText("Message"), { target: { value: "Where is my order?" } });
    fireEvent.click(screen.getByLabelText("Send"));

    await waitFor(() => expect(screen.getByText("O-5002")).toBeInTheDocument());
    expect(screen.getByText("Used 1 tool")).toBeInTheDocument();
    const [, init] = fetchMock.mock.calls[1] as unknown as [string, RequestInit];
    expect(JSON.parse(String(init.body))).toEqual({ message: "Where is my order?", conversation_id: null });
  });
});
