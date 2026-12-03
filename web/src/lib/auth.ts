import type { AuthProviderProps } from "react-oidc-context";

import { env } from "@/lib/env";

/** OIDC Authorization Code + PKCE against Keycloak. */
export const oidcConfig: AuthProviderProps = {
  authority: `${env.keycloakUrl}/realms/${env.keycloakRealm}`,
  client_id: env.keycloakClientId,
  redirect_uri: `${window.location.origin}/`,
  post_logout_redirect_uri: `${window.location.origin}/`,
  response_type: "code",
  scope: "openid profile email",
  automaticSilentRenew: true,
  onSigninCallback: () => {
    window.history.replaceState({}, document.title, window.location.pathname);
  },
};
