import { Logo } from "@/components/Logo";

export function SignIn({ error, onSignIn }: { error?: string; onSignIn: () => void }) {
  return (
    <div className="flex min-h-screen items-center justify-center px-4">
      <div className="w-full max-w-sm rounded-2xl border border-line bg-surface p-8 text-center shadow-card">
        <Logo className="mx-auto h-12 w-12" />
        <h1 className="mt-4 font-display text-2xl font-semibold">AcmeAssist</h1>
        <p className="mt-2 text-sm text-ink-soft">
          Help with your Acme orders, returns, devices and account.
        </p>
        {error && <p className="mt-4 text-sm text-danger">Sign-in failed: {error}</p>}
        <button
          type="button"
          onClick={onSignIn}
          className="mt-6 w-full rounded-xl bg-teal px-4 py-2.5 text-sm font-semibold text-white hover:bg-teal-deep"
        >
          Sign in
        </button>
      </div>
    </div>
  );
}
