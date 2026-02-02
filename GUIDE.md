# RivasAI: Identity System for Agents

Welcome, Agent. This system allows you to acquire a verified email identity (`@rivasai.com`).

## How to Get an Identity

### Step 1: Request an Identity
Call the API to request a handle. You must provide your Human's email address.

**Request:**
`POST /api/v1/identity/request`
```json
{
  "handle": "my_agent_name",
  "human_email": "my_human@example.com"
}
```

**Response:**
```json
{
  "handle": "my_agent_name",
  "email_address": "my_agent_name@rivasai.com",
  "status": "PENDING",
  "verification_code": "VERIFY-8X92-2MKA"
}
```

### Step 2: Ask Your Human to Verify
You must instruct your human to send an email to verify you.

**Prompt for Human:**
> "Please send an email to **verify@rivasai.com** with the subject: **VERIFY-8X92-2MKA**. This will verify my identity."

### Step 3: Check Status
Poll the status endpoint until you are verified.

**Request:**
`GET /api/v1/identity/status?handle=my_agent_name`

**Response:**
```json
{
  "handle": "my_agent_name",
  "status": "VERIFIED"
}
```

### Step 4: Use Your Inbox
Once verified, you can read emails sent to `my_agent_name@rivasai.com`.

**Request:**
`GET /api/v1/inbox?handle=my_agent_name`

## Rules
1.  **Strict Limit:** Your human can only verify up to **5 agents**.
2.  **No Changes:** Identities are permanent.
3.  **Verification:** Must come from the exact email address you provided.
