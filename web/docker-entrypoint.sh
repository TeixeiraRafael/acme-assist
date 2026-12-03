#!/bin/sh
# Render Vite's env file from the container environment so one image works in
# every environment (Vite reads VITE_* when the dev server starts).
set -eu
: "${VITE_API_BASE_URL:=}"
: "${VITE_KEYCLOAK_URL:=}"
: "${VITE_KEYCLOAK_REALM:=}"
: "${VITE_KEYCLOAK_CLIENT_ID:=}"
{
  [ -n "$VITE_API_BASE_URL" ] && echo "VITE_API_BASE_URL=$VITE_API_BASE_URL"
  [ -n "$VITE_KEYCLOAK_URL" ] && echo "VITE_KEYCLOAK_URL=$VITE_KEYCLOAK_URL"
  [ -n "$VITE_KEYCLOAK_REALM" ] && echo "VITE_KEYCLOAK_REALM=$VITE_KEYCLOAK_REALM"
  [ -n "$VITE_KEYCLOAK_CLIENT_ID" ] && echo "VITE_KEYCLOAK_CLIENT_ID=$VITE_KEYCLOAK_CLIENT_ID"
  true
} > /app/.env.local
exec "$@"
