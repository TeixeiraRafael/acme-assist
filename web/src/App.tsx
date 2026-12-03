import { useAuth } from "react-oidc-context";

import { ChatPage } from "@/components/ChatPage";
import { SignIn } from "@/components/SignIn";

export function App() {
  const auth = useAuth();
  if (auth.isLoading) {
    return <div className="flex min-h-screen items-center justify-center text-ink-soft">Loading…</div>;
  }
  if (!auth.isAuthenticated) {
    return <SignIn error={auth.error?.message} onSignIn={() => void auth.signinRedirect()} />;
  }
  return <ChatPage />;
}
