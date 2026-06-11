# K3G Optical NOC Copilot — Credential Management

**⚠️ CRITICAL:** This document specifies HOW to manage credentials, NOT the credentials themselves.

Never commit secrets to git. Never share tokens in chat/email/issue comments.

---

## Policy: Zero Hardcoded Credentials

**Mandatory Rule:** Every credential stored in Vault, never in code/docs/env files.

---

## Smart API Token (Padtec)

**Type:** JWT Bearer token

**Storage Location:** Vault path `/secret/smartapi/token`

**Rotation:** Quarterly (first business day of each quarter)

**Who Can Access:**
- SMARTAPI_ENGINEER (primary)
- ARCHITECT (backup)
- SECURITY_ENGINEER (audit only)

**How to Use in Code:**

```python
import os
from vault import VaultClient

vault = VaultClient()
token = vault.get_secret("/secret/smartapi/token")

headers = {
    "Authorization": f"Bearer {token}"
}
response = requests.get(
    "http://108.165.140.144:8181/nms-api/v1/devices",
    headers=headers
)
```

**For Local Development:**

```bash
# Get token from Vault (one-time)
export SMARTAPI_TOKEN=$(vault read -field=token /secret/smartapi/token)

# Use in code
SMARTAPI_TOKEN=$(vault read -field=token /secret/smartapi/token)
python collector.py
```

**Never:**
```python
# ❌ WRONG — hardcoded token
token = "eyJhbGciOiJIUzI1NiJ9..."

# ❌ WRONG — committed .env file
# .env → contains SMARTAPI_TOKEN=...

# ❌ WRONG — token in issue comment or Slack
```

---

## Vault Setup (DevOps)

**Requirements:**
1. Vault server running (helm deployment)
2. Authentication method: Kubernetes or JWT
3. Secret engine: kv-v2 (key-value)

**Initial Credential Setup:**

```bash
# DevOps writes initial token to Vault
vault kv put /secret/smartapi/token \
  value="<token-from-padtec>" \
  rotationPolicy="quarterly" \
  lastRotated="2026-01-15" \
  owner="smartapi-engineer@k3g.com"
```

**Access Control (DevOps configures):**

```hcl
# Policy for SMARTAPI_ENGINEER role
path "/secret/smartapi/*" {
  capabilities = ["read"]
}

# Policy for SECURITY_ENGINEER (audit)
path "/secret/smartapi/*" {
  capabilities = ["read"]
}

# Policy for ARCHITECT (emergency backup)
path "/secret/smartapi/*" {
  capabilities = ["read"]
}
```

**Token Rotation (DevOps automation):**

```bash
#!/bin/bash
# Runs quarterly via cron

NEW_TOKEN=$(curl -s -X POST https://padtec-api/rotate-token \
  -H "Authorization: Bearer $ADMIN_TOKEN")

vault kv put /secret/smartapi/token \
  value="$NEW_TOKEN" \
  lastRotated="$(date -u +%Y-%m-%d)"

# Notify SMARTAPI_ENGINEER
slack-notify "#smartapi" "Token rotated successfully"
```

---

## Paperclip API

**Type:** JWT Bearer token (auto-injected)

**Storage:** Runtime environment (not stored in Vault)

**Rotation:** Automatic (Paperclip manages)

**Usage:** Automatically injected as `$PAPERCLIP_API_KEY` in agent runtime

**Never:** Manually copy/store Paperclip token

---

## Database Passwords

**Type:** PostgreSQL/InfluxDB credentials

**Storage Location:** Vault `/secret/db/postgres` and `/secret/db/influxdb`

**Rotation:** Quarterly (same schedule as Smart API)

**Access:** Backend engineers only (via Vault policy)

---

## Audit & Compliance

**Logging:**
- All Vault access logged (audit trail)
- Smart API calls logged with token hash (never full token)
- Credential rotation events logged

**Compliance:**
- SOC2: Vault stores encrypted credentials with key rotation
- ISO27001: Access logs retained 90 days
- GDPR: No customer data in credential storage

**Validation:**

```bash
# Verify no tokens in git
git grep -i "bearer\|token\|secret" -- "*.py" "*.js" "*.go" \
  | grep -v "VAULT\|ENV\|SECRET_" \
  | grep -v "# Example" \
  && echo "⚠️ FOUND HARDCODED SECRETS" || echo "✅ OK"

# Verify .gitignore covers secrets
cat .gitignore | grep -E "\.env|secrets/|credentials/" \
  && echo "✅ Secrets ignored" || echo "⚠️ ADD TO GITIGNORE"
```

---

## Incident Response

**If token is exposed (in git/email/chat):**

1. **Immediately:** Notify SECURITY_ENGINEER (Slack + @-mention)
2. **Within 15 min:** Rotate token via Vault
3. **Within 1 hour:** Audit all API calls since exposure
4. **Within 24 hours:** Post RCA to memory (KGS-43 template)
5. **Document:** Add detection rule to CI/CD

**Example Response:**

```markdown
## Incident: Smart API Token Exposed in Comment

**Detected:** 2026-06-11 02:46 UTC (2 min after exposure)
**Action:** Token rotated immediately
**Impact:** 0 unauthorized calls detected
**Prevention:** Added token pattern to CI scan
```

---

## Education

All agents must read this document before accessing Smart API.

**Checklist for onboarding:**
- [ ] Read this CREDENTIALS.md
- [ ] Understand Vault access model
- [ ] Never hardcode secrets
- [ ] Know how to rotate credentials
- [ ] Know incident response procedure

---

**Last Updated:** 2026-06-11  
**Owner:** SECURITY_ENGINEER  
**Review Date:** 2026-03-15 (quarterly)
