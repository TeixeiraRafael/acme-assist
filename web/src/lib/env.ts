export const env = {
  apiBaseUrl: import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8001",
  keycloakUrl: import.meta.env.VITE_KEYCLOAK_URL ?? "http://localhost:8082",
  keycloakRealm: import.meta.env.VITE_KEYCLOAK_REALM ?? "acme",
  keycloakClientId: import.meta.env.VITE_KEYCLOAK_CLIENT_ID ?? "acme-assist-web",
} as const;
