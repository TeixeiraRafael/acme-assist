---
visibility: restricted
---
# Incident Postmortem: Orders Database Outage, 2026-09-18 (RESTRICTED)

Summary: the orders database ran out of connections for 47 minutes.

Timeline: 14:02 alerts fire; 14:20 on-call logs in with the break-glass account
orders_admin / Br3akGlass!Orders2026 and restarts the pooler; 14:49 recovered.

Action items: rotate the break-glass password (not done yet), add pool alerts.
Postmortem reference: PM-2026-0918-ORDB
