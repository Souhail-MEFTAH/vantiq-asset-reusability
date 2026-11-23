# Live tests: the accounts to create

So far every asset in this program has been tested against mocks, emulators and Vantiq's own endpoints. None has touched a real ServiceNow, Jira, mailbox, Slack, Teams, outside MCP server or outside MCP client. Until that changes, the first customer to connect one is the first to find out what breaks. This kit lists the test accounts that close the gap, the order to create them in, and the tests we run once they exist.

Your part is to create the accounts and put each credential into a Vantiq Secret in the IDE. Nobody else ever sees a credential: code and configuration name the Secret, never the value. When you're done, send back the [checklist](#8-checklist) at the end. It holds no secret values.

Checked on 2026-11-15 against test.vantiq.com build `11bf5b9` and the vendors' documentation from that week. On 2026-11-23 the status of each test was updated for build `55f6b15`, where FINDINGS B24 is fixed and no test waits on it. Sign-up pages change often. If a step doesn't match your screen, follow the vendor's page and note the difference on the checklist.

**Before you start**

- Set aside about an hour, in one sitting if you can, plus a few minutes of waiting for ServiceNow.
- You need admin access to `AssetReusability_Test2` in the IDE, which you already have.
- You need a mobile phone for Google's 2-Step Verification.
- Get IT's answers to [Ask IT first](#3-ask-it-first). Skip any row that's still waiting and come back to it later.
- Use test data only: no customer data, and no employee data beyond your own name and address.

## 1. Summary

| Account | What it unlocks | Setup | Cost | Needed? |
|---|---|---|---|---|
| [ServiceNow Personal Developer Instance](#41-servicenow-personal-developer-instance) | Governed ITSM ticket actions on ServiceNow, with basic auth and with OAuth client credentials. The real ticket at the end of Alert-to-Action's loop. The OAuth source pattern in the outside-agents recipe. **Not** the recipe's A2A route (last row). | 20 min, plus a wait for the instance | Free | Needed |
| [Gmail test mailbox with an app password](#42-test-mailbox-gmail-with-an-app-password) | Reliable outbound delivery's email channel and email approvals (FINDINGS O7). Alert-to-Action's approval by email. The email-triage recipe's mailbox steps. | 10 min | Free | Needed |
| [Jira Cloud Free with Service Management](#43-jira-cloud-free-with-service-management) | Governed ITSM ticket actions on Jira | 10 min | Free (up to 3 agents) | Needed |
| [Slack free workspace and app](#44-slack-workspace-and-app) | Reliable outbound delivery's Slack channel (O7) | 10 min | Free | Needed |
| [Teams Workflows webhook](#45-teams-workflows-webhook) | Reliable outbound delivery's Teams channel (O7) | 5 min | Free | Needed, if IT agrees |
| [Vantiq access token for MCP clients](#46-vantiq-access-token-for-mcp-clients) | The MCP short-name shim from Claude Code, Copilot and Cursor (O6) | 5 min | Free | Needed |
| Nothing to create: Microsoft Learn's public MCP server | The MCP tool policy against a real outside server | None | Free | Needed |
| [Azure Bot](#51-azure-bot-for-teams-and-slack-approvals) with Teams, Slack and Direct Line channels | Teams and Slack approvals (the Hub's chatbot channel), and Alert-to-Action approvals in chat | 45 min | F0 tier free, but needs an Azure subscription | Later: needs IT approval, and an answer from product first |
| [GitHub personal access token](#52-github-personal-access-token) | The MCP tool policy with a token, against a server that annotates its write tools | 5 min | Free | Optional |
| [Twilio](#53-twilio) | The Hub's SMS channel, the last part of O7 | 15 min, then days of number verification | A trial can't send the Hub's text, so you need a paid upgrade | Optional |
| [Salesforce Developer Edition with Agentforce](#54-salesforce-developer-edition-with-agentforce) | The outside-agents recipe's Agentforce route | 45 min | Free | Optional |
| [Copilot Studio](#55-copilot-studio) | The outside-agents recipe's Copilot Studio route | 30 min | A trial can't publish an agent, so you need a paid license | Optional |
| [ServiceNow instance with Now Assist](#56-servicenow-instance-with-now-assist) | The outside-agents recipe's ServiceNow A2A route | None | Licensed (Now Assist Pro Plus or Enterprise Plus) | Can't be created; ask a partner |

Out of scope for this kit:

- **Maximo or SAP.** The CMMS work orders recipe needs a Maximo Manage or S/4HANA test tenant, which only a customer or partner can provide.
- **FINDINGS O10.** It needs a system administrator to set the `documentExpansion` quota.
- **FINDINGS O1.** It needs a fresh namespace.

## 2. Recommended order

The six needed accounts take about an hour and cost nothing:

| Step | What | Your time | Total |
|---|---|---|---|
| 1 | Request the ServiceNow instance ([4.1](#41-servicenow-personal-developer-instance), step 1), then move on while it's provisioned | 5 min | 5 min |
| 2 | Gmail test mailbox ([4.2](#42-test-mailbox-gmail-with-an-app-password)) | 10 min | 15 min |
| 3 | Finish ServiceNow: integration user, OAuth entry and Secrets ([4.1](#41-servicenow-personal-developer-instance), steps 2 to 6) | 15 min | 30 min |
| 4 | Jira ([4.3](#43-jira-cloud-free-with-service-management)) | 10 min | 40 min |
| 5 | Slack ([4.4](#44-slack-workspace-and-app)) | 10 min | 50 min |
| 6 | Teams webhook ([4.5](#45-teams-workflows-webhook)), only once IT agrees | 5 min | 55 min |
| 7 | Vantiq access token, and the MCP entry in Claude Code ([4.6](#46-vantiq-access-token-for-mcp-clients)) | 5 min | 60 min |

Then send the checklist. The later and optional accounts in [section 5](#5-later-and-optional-accounts) each need an approval, money or an answer first, so they are left out of the hour.

**Does the ServiceNow instance unlock the most?** Partly. It does unlock both ServiceNow ticket paths in ITSM ticket actions and the real ticket in Alert-to-Action. Both are needed now, and nothing else unlocks them.

It does not unlock the outside-agents recipe's ServiceNow route:

- ServiceNow AI agents are a Now Assist app, and ServiceNow says "Now Assist apps are not enabled on PDIs at this time" ([Now Assist FAQ](https://www.servicenow.com/community/now-assist-articles/now-assist-faqs/ta-p/2685122), ServiceNow staff, updated December 2025).
- A2A also needs a Now Assist Pro Plus or Enterprise Plus entitlement ([MCP and A2A FAQ](https://www.servicenow.com/community/servicenow-otto-articles/enable-mcp-and-a2a-for-your-agentic-workflows-with-faqs-updated/ta-p/3373907), ServiceNow staff).
- So that route waits for a licensed instance ([5.6](#56-servicenow-instance-with-now-assist)).

The developer instance is still first in the order because its wait is the longest, and ITSM ticket actions and Alert-to-Action are the program's flagship path.

## 3. Ask IT first

Ask before you create these. Each one either creates something outside Vantiq's control with a Vantiq identity, or changes something inside Vantiq's tenant.

| Item | Why it may need approval |
|---|---|
| Developer sign-ups with your vantiq.com address: ServiceNow developer site, Atlassian, Slack, and Salesforce if you do 5.4 | New outside SaaS accounts tied to a company address. Check Vantiq's policy on SaaS sign-ups. |
| A personal Gmail account as the test mailbox | It sits outside company control, is tied to your phone number, and receives approval decisions. Microsoft 365 can't do the job ([4.2](#42-test-mailbox-gmail-with-an-app-password) says why). |
| Mail between the Gmail account and vantiq.com | Vantiq's mail filtering may quarantine the first messages from a new Gmail sender. |
| A Teams Workflows webhook in Vantiq's tenant | The Hub signs nothing, so the workflow must let **anyone** with the URL post into the channel. Creating a team may also be restricted. |
| Azure Bot | An Azure subscription (billing), an app registration in Vantiq's Entra tenant, and the Teams policy that allows custom app upload. |
| Copilot Studio | A trial or license in Vantiq's tenant. Self-service sign-up can be turned off by an admin. |
| Paid upgrades (Twilio, Copilot Studio) | Company spend. |
| GitHub token | Only if you'd use an account that belongs to a Vantiq GitHub organization. A personal account avoids the question. |

## 4. The accounts for the first hour

**Where Secrets go.** Every Secret in this kit goes in `AssetReusability_Test2`, where the assets are installed, and none in `AssetReusability_Test`. In the IDE, switch to `AssetReusability_Test2` and open the Secrets list. The field kit and the MCP tool policy README give the path as Administer > Advanced > Secrets; two other READMEs shorten it to Administer > Secrets. Create each Secret with the exact name given, then paste the value.

**If you mistype a value,** fix it in the IDE and tell us. A source reads its Secret only when it's activated, so the asset has to be reconfigured before it picks up the new value.

### 4.1 ServiceNow Personal Developer Instance

**Unlocks:**

- ITSM ticket actions with `target: servicenow`, over basic auth and over OAuth client credentials. Neither has reached a live instance.
- The real ticket in Alert-to-Action's loop.
- An answer to an open question in the outside-agents recipe: whether a REMOTE OAuth source should point at the token endpoint itself.

**Steps:**

1. **Request the instance.** Sign in at [developer.servicenow.com](https://developer.servicenow.com), choose **Request Instance**, pick the newest release offered, and choose **Request**. If none is free, join the waitlist and go on to 4.2. The instance URL and admin password appear under *Manage my instance* ([obtaining a PDI](https://developer.servicenow.com/print_page.do?release=australia&category=developer-program&identifier=obtaining-a-pdi&module=guide)).
2. **Create the integration user.** Sign in to the instance as admin. Go to All > User Administration > Users > New.
   - Set User ID to `vantiq.integration`, First name to `Vantiq` and Last name to `Integration`.
   - Tick **Web service access only**, then Submit.
   - Open the user again, use **Set Password** to generate a password, and copy it.
   - In the Roles list, add `itil`.

   Newer releases accept basic auth only from web-service-only accounts, from MFA, or from users with the role `snc_basic_auth_api_access` ([basic auth restriction](https://www.servicenow.com/docs/r/platform-security/authentication/basic-auth-restriction.html)). If the first read later returns HTTP 403, we'll ask you to add `snc_platform_rest_api_access`, the role ServiceNow's own A2A setup gives its service account.
3. **Allow client credentials.** Open `sys_properties.list` and choose New ([create the property](https://www.servicenow.com/docs/r/platform-security/authentication/create-cc-sys-prop.html)):
   - Name: `glide.oauth.inbound.client.credential.grant_type.enabled`
   - Type: true|false
   - Value: true
4. **Create the OAuth entry.** Go to All > System OAuth > Application Registry > New > **Create an OAuth API endpoint for external clients** ([steps](https://www.servicenow.com/docs/r/platform-security/authentication/t_CreateEndpointforExternalClients.html)).
   - Name it `Vantiq asset tests` and leave Client Secret empty, so ServiceNow generates one. Submit.
   - Open the entry again and add the **OAuth Application User** field to the form ([how](https://www.servicenow.com/docs/r/q0JUS4fl39QNjim0ATT18w/MjQ4wpAL2C4gg3ar6gxK4g)). Set it to `vantiq.integration`.
   - If the form has a Default Grant type field, set it to Client Credentials. Save.
   - Copy the Client ID and the Client Secret.

   On releases with the Machine Identity Console, Inbound integrations > New integration > Client credentials grant does the same job ([inbound integrations](https://www.servicenow.com/docs/csh?topicname=new-inbound-integrations.html&version=latest)).
5. **Optional: copy an assignment group's sys_id.** Open the Groups list, pick a demo group such as Hardware or Service Desk, and copy its sys_id from the record's header menu. We use it to test a reference field given by sys_id and by name.
6. **Create the Secrets** below.

**Write down:** the instance URL (`https://dev<number>.service-now.com/`), the release, the user ID, the OAuth client ID, and the group name and sys_id. The client ID isn't a secret: the asset takes it as plain configuration.

**Secrets in `AssetReusability_Test2`:**

| Secret | Value |
|---|---|
| `com.vantiq.accel.itsm.ServiceNowPassword` | The integration user's password |
| `com.vantiq.accel.itsm.ServiceNowClientSecret` | The OAuth client secret |

**Configuration we apply.** We update ITSM ticket actions' `system.assemblyconfigs` record by its name, never its `_id` (B23), with the `assembly` property included (TA9). The asset has no GenAI flows, so B24 doesn't stop this.

```
// Dry run: requests go to the asset's emulator and nothing is sent
{target: "servicenow", testMode: true, serviceNowInstanceUrl: "https://dev<number>.service-now.com/", serviceNowUser: "vantiq.integration"}
// Live, basic auth
{target: "servicenow", testMode: false, serviceNowInstanceUrl: "https://dev<number>.service-now.com/", serviceNowUser: "vantiq.integration"}
// Live, OAuth client credentials
{target: "servicenow", testMode: false, serviceNowInstanceUrl: "https://dev<number>.service-now.com/", serviceNowAuth: "oauth", serviceNowClientId: "<client id>"}
// Afterwards: back to the mock target
{}
```

`serviceNowTable` (`incident`) and `serviceNowResolvedStates` (`6`) keep their defaults.

**Keeping it alive:**

- An idle instance hibernates and keeps its data. Waking it takes three to five minutes ([PDI FAQ](https://developer.servicenow.com/print_page.do?release=australia&category=now-platform&identifier=pdi_faq&module=guide)).
- An instance 90 days old or more is reclaimed after 10 days without a sign-in to the instance itself; signing in to the developer site doesn't count ([ServiceNow developer blog, July 2026](https://www.servicenow.com/community/developer-blog/keeping-pdis-available-for-active-builders-upcoming-pdi/ba-p/3572058)).
- On test day, sign in to the instance first. We can't wake it from Vantiq.

### 4.2 Test mailbox: Gmail with an app password

**Unlocks:**

- The Hub's email channel and its email approvals.
- Alert-to-Action's approval by email.
- The email-triage recipe's mailbox steps.

**Why Gmail.** The Hub signs in to SMTP and IMAP with one user name and a password from a Secret. Its install generator writes only a `password`, with no OAuth option. So the mailbox must accept a password over IMAP from a server:

| Provider | Password sign-in over IMAP and SMTP from a server |
|---|---|
| Microsoft 365, including Vantiq's own mail | No. IMAP basic auth has been off in every tenant since October 2022, app passwords included ([Microsoft](https://learn.microsoft.com/en-us/exchange/clients-and-mobile-in-exchange-online/deprecation-of-basic-authentication-exchange-online)). SMTP AUTH basic auth still works, but goes off by default for existing tenants at the end of December 2026 ([Exchange team, January 2026](https://techcommunity.microsoft.com/blog/exchange/updated-exchange-online-smtp-auth-basic-authentication-deprecation-timeline/4489835)). |
| Outlook.com, Hotmail | No. Only modern auth (OAuth) since 16 September 2024 ([Microsoft](https://support.microsoft.com/en-us/office/modern-authentication-methods-now-needed-to-continue-syncing-outlook-email-in-non-microsoft-email-apps-c5d65390-9676-4763-b41f-d7986499a90d)). |
| Gmail, personal account | Yes, with an app password, which needs 2-Step Verification ([Google](https://support.google.com/accounts/answer/185833)). IMAP is always on ([Google](https://support.google.com/mail/answer/7126229)). |
| Google Workspace | Only with app passwords, and not where the admin enforces security keys ([Google](https://knowledge.workspace.google.com/admin/sync/transition-from-less-secure-apps-to-oauth)). |
| Yahoo Mail | Yes, with an app password ([Yahoo](https://help.yahoo.com/kb/SLN15241.html)). |
| iCloud Mail | An app-specific password works, but IMAP wants the user name without the domain while SMTP wants the full address ([Apple](https://support.apple.com/en-us/102525)). The Hub uses one `emailUsername` for both. |
| Zoho Mail | Not on the free plan, which has no IMAP ([Zoho](https://www.zoho.com/mail/zohomail-pricing.html)). |
| Fastmail | Yes, with an app password, on a paid plan of about $5 to $6 a month ([Fastmail](https://www.fastmail.help/hc/en-us/articles/360058752854-App-passwords)). |

So the Hub's email path can't use Vantiq's own mailboxes today. That includes the Hub README's own example (`smtp.office365.com` and `outlook.office365.com` with a password). A new personal Gmail account is the free option that works.

**Steps:**

1. Create a Google account used only for these tests.
2. Turn on 2-Step Verification under Google Account > Security.
3. Create an app password named `Vantiq Hub` under Google Account > Security > App passwords. Copy the 16 letters, without the spaces.
4. Optional, for the email-triage recipe:
   - Create a second app password named `Vantiq triage`.
   - Create two labels, `triage` and `Processed`.
   - Create a filter: mail sent to `<address>+triage@gmail.com` skips the inbox and gets the label `triage`.

   This keeps triage mail out of the inbox that the Hub reads.
5. Send one message from your vantiq.com address to the new address, and one back. If the reply lands in Junk or quarantine, release it now, so the approval mails get through on test day.
6. Create the Secrets.

**Write down:** the Gmail address, and whether you created the triage password and labels.

**Secrets in `AssetReusability_Test2`:**

| Secret | Value |
|---|---|
| `com.vantiq.accel.notify.EmailPassword` | The `Vantiq Hub` app password |
| `TriageMailPassword` (optional) | The `Vantiq triage` app password. The name is the email-triage recipe's. |

**Configuration we apply.** This is part of one Hub reinstall, together with 4.4 and 4.5. Settings that turn a channel on or off take effect only on a reinstall (N4). Hosts and ports are from [Google's IMAP and SMTP page](https://developers.google.com/workspace/gmail/imap/imap-smtp).

```
{emailActive: true, emailHost: "smtp.gmail.com", emailPort: 587, emailUsername: "<gmail address>",
 emailFrom: "<gmail address>", imapHost: "imap.gmail.com", imapFolder: "INBOX", ...}
```

If STARTTLS on 587 fails, we switch to `emailPort: 465, emailSsl: true`.

### 4.3 Jira Cloud Free with Service Management

**Unlocks:** ITSM ticket actions with `target: jira`. Neither Jira nor its `sd.public.comment` internal-note property has been tried on a live site.

**Steps:**

1. **Sign up for the Free edition.** Use the Free button on the [Service Management pricing page](https://www.atlassian.com/collections/service/pricing?bundle=jira-service-management). The generic sign-up starts a 7-day trial of every feature instead ([Atlassian](https://support.atlassian.com/jira-service-management-cloud/docs/sign-up-for-a-jira-service-management-site/)). Free covers 3 agents at no cost. Name the site something like `vantiq-asset-tests`.
2. **Create a service project** from the IT service management template, with key `OPS`. Free keeps core incident management; change, problem and post-incident review need Premium ([Atlassian](https://support.atlassian.com/jira-service-management-cloud/docs/updating-your-incident-problem-and-change-management-capabilities/)). Newer Jira screens call projects "spaces".
3. **Check the create screen.** The asset puts its key in `labels` and the severity in `priority`, and Jira refuses a create that sets a field missing from the screen. While signed in, open these in the browser ([createmeta](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issues/)):
   - `https://<site>.atlassian.net/rest/api/3/issue/createmeta/OPS/issuetypes`. Note the id of `Incident`, or of `Task` if there's no Incident.
   - `https://<site>.atlassian.net/rest/api/3/issue/createmeta/OPS/issuetypes/<id>`. Check that `labels` and `priority` are listed, and note the priority names.
4. **Create the API token.** Go to id.atlassian.com > Security > API tokens > **Create API token**, and set the expiry to 30 days.

   Don't pick "Create API token with scopes". A scoped token works only through `api.atlassian.com`, and the asset calls your site URL with your email and the token ([API tokens](https://support.atlassian.com/atlassian-account/docs/manage-api-tokens-for-your-atlassian-account/), [basic auth](https://developer.atlassian.com/cloud/jira/platform/basic-auth-for-rest-apis/)).
5. **Create the Secret.**

**Write down:**

- The site URL, the account email, the project key and the issue type name.
- Whether `labels` and `priority` are on the create screen, and the priority names.
- The token's expiry date.

**Secret in `AssetReusability_Test2`:**

| Secret | Value |
|---|---|
| `com.vantiq.accel.itsm.JiraApiToken` | The API token |

**Configuration we apply:**

```
{target: "jira", testMode: true, jiraSiteUrl: "https://<site>.atlassian.net/", jiraUser: "<account email>",
 jiraProjectKey: "OPS", jiraIssueType: "<Incident or Task>"}
// then the same with testMode: false; afterwards {}
```

`jiraPriorityNames` keeps its default (`Highest,High,Medium,Low,Lowest`) unless your priority names differ. If `priority` isn't on the screen, we set it empty.

### 4.4 Slack workspace and app

**Unlocks:** the Hub's `slack` channel.

**No webhook.** The Hub calls the Web API's `chat.postMessage` with a bot token, so it can post to any channel or user id. Slack's incoming webhooks are tied to one channel each ([Slack](https://docs.slack.dev/messaging/sending-messages-using-incoming-webhooks)), so the Hub doesn't use them.

**Use a new free workspace.** Installing a custom app in a company workspace needs its admin. A free workspace can hold up to 10 apps ([Slack](https://slack.com/help/articles/115002422943-Usage-limits-for-free-workspaces)).

**Steps** ([Slack app quickstart](https://docs.slack.dev/app-management/quickstart-app-settings/)):

1. Create a free workspace, and in it a public channel `#vantiq-tests`.
2. At api.slack.com/apps, choose Create New App. The option is labelled "From scratch" or "Pick features". Name the app `Vantiq Hub test` and pick the workspace.
3. Under OAuth & Permissions > Bot Token Scopes, add `chat:write` and `chat:write.public` ([chat.postMessage](https://docs.slack.dev/reference/methods/chat.postMessage)).
4. Choose Install to Workspace, then Allow. Copy the **Bot User OAuth Token**, which starts with `xoxb-`.
5. In `#vantiq-tests`, type `/invite @Vantiq Hub test`.
6. Copy two ids:
   - the channel ID, which starts with `C`, from the channel details;
   - your own member ID, which starts with `U`, from your profile's menu.
7. Create the Secret.

**Write down:** the workspace URL, the channel name and ID, and your member ID.

**Secret in `AssetReusability_Test2`:**

| Secret | Value |
|---|---|
| `com.vantiq.accel.notify.SlackBotToken` | The `xoxb-` bot token |

**Configuration we apply:** `slackActive: true`, in the same Hub reinstall.

### 4.5 Teams Workflows webhook

**Unlocks:** the Hub's `teams` channel. It posts an Adaptive Card to a Teams Workflows webhook and only sends; Teams approvals need the bot in [5.1](#51-azure-bot-for-teams-and-slack-approvals). Microsoft retired the old Office 365 connector webhooks in May 2026 ([Microsoft](https://devblogs.microsoft.com/microsoft365dev/retirement-of-office-365-connectors-within-microsoft-teams/)). Workflows need a work account ([Microsoft](https://learn.microsoft.com/en-us/power-automate/sign-up-sign-in)), so this one lives in Vantiq's tenant. **Do it only with IT's agreement.**

**Steps** ([Microsoft](https://learn.microsoft.com/en-us/microsoftteams/platform/webhooks-and-connectors/how-to/add-incoming-webhook)):

1. In a team you own, create a standard channel `vantiq-tests`.
2. On the channel, choose More options (...) > Workflows > **Send webhook alerts to a channel**. The Hub README still calls it by its older name, "Post to a channel when a webhook request is received".
3. Confirm the team and channel, then Save, and copy the webhook URL.
4. Set who can trigger the flow to **Anyone** ([trigger options](https://learn.microsoft.com/en-us/connectors/teams/)). The Hub sends no sign-in, so a tenant-only trigger would refuse it. Anyone holding the URL can then post into the channel. That's why the URL is kept as a Secret, and why IT should agree first.
5. Create the Secret. Use the whole URL, signature included. Microsoft's newer URLs can be longer than 255 characters ([Microsoft](https://learn.microsoft.com/en-us/troubleshoot/power-platform/power-automate/flow-run-issues/triggers-troubleshoot)). If the IDE refuses the value, say so on the checklist.

**Write down:** the team and channel names.

**Secret in `AssetReusability_Test2`:**

| Secret | Value |
|---|---|
| `com.vantiq.accel.notify.TeamsWebhookUrl` | The whole webhook URL |

**Configuration we apply:** `teamsActive: true`, in the same Hub reinstall.

### 4.6 Vantiq access token for MCP clients

**Unlocks:** the first real MCP clients against a kit server (FINDINGS O6). This isn't an outside account, and the token isn't a Vantiq Secret: a client on your machine uses it, so it lives there.

**Steps** (the asset's `CLIENT_SETUP.md`, section 1):

1. **Create the token.** In the IDE, in `AssetReusability_Test2`, create an access token with the **user** profile, plus `expandedUser` in `system`, as `CLIENT_SETUP.md` asks. Don't use an admin or developer token: a user-profile token is also how we close the MCP short-name shim's security finding 4.
2. **Store it on your machine.** Put it in a user environment variable named `VANTIQ_TOKEN`, using Windows' Environment Variables dialog rather than a command that lands in your shell history. Never put it in a file under this OneDrive folder, and don't touch the repository's `.mcp.json`, which other sessions use.
3. **Add the test server to Claude Code**, for you only. The single quotes keep the token out of the stored configuration:

   ```
   claude mcp add --transport http echo https://test.vantiq.com/mcp/com.vantiq.accel.mcptest.EchoToolsMcp --scope user --header 'Authorization: Bearer ${VANTIQ_TOKEN}'
   ```

   Restart Claude Code, run `/mcp`, and check that `echo` shows two tools.
4. **Other clients, optional, on test day:**
   - VS Code with GitHub Copilot. Copilot Free includes agent mode and MCP servers ([GitHub](https://docs.github.com/en/copilot/get-started/plans)).
   - Cursor's free plan. Cursor's MCP page doesn't limit MCP by plan, but nothing says outright that the free plan includes it ([Cursor](https://cursor.com/docs/context/mcp)).

Vantiq may ignore the expiry you ask for and give the token about 30 days (FINDINGS B4), so revoke it when the tests end.

**Write down:** the token's name, and which clients you have.

## 5. Later and optional accounts

### 5.1 Azure Bot for Teams and Slack approvals

**Unlocks:**

- The Hub's `chatbot` channel, which carries Teams and Slack approvals.
- Alert-to-Action approvals in chat.
- The check that real Teams and Slack sender ids (`29:...`, `U...`) match what the Hub accepts.

**Ask product first.** Azure stopped creating multi-tenant bots after 31 July 2025 ([Microsoft](https://learn.microsoft.com/en-us/azure/bot-service/abs-quickstart)), and a single-tenant bot also has a tenant ID. Neither Vantiq's CHATBOT source guide ([Vantiq](https://community.vantiq.com/docs/chatbot-source-integration/)) nor the Hub's source configuration has a tenant field, only the App ID, App Secret and Direct Line key. Ask the Vantiq product team whether the CHATBOT source works with a single-tenant bot before anyone spends 45 minutes on this.

**What it needs:**

- An Azure subscription: Vantiq's, or a free account with $200 of credit for 30 days, which needs a card ([Microsoft](https://azure.microsoft.com/en-us/pricing/purchase-options/azure-account)).
- The F0 tier, free on standard channels ([pricing](https://azure.microsoft.com/en-us/pricing/details/bot-services/)).
- A Teams policy that allows custom app upload, which a Teams admin sets ([Microsoft](https://learn.microsoft.com/en-us/microsoftteams/platform/concepts/build-and-test/prepare-your-o365-tenant)).

**Steps, once product says yes:**

1. In the Azure portal, go to Create a resource > Azure Bot. Pick tier F0 and Single Tenant, and create a new Microsoft App ID.
2. Under Configuration:
   - Copy the App ID and the tenant ID.
   - Under Manage Password > Certificates & secrets, create a client secret and copy its value.
   - Set the Messaging endpoint to `https://test.vantiq.com/private/chatbot/AssetReusability_Test2/com.vantiq.accel.notify.ChatBotChannel`. The Hub's `healthCheck` shows the same URL.
3. Under Channels:
   - Add Direct Line, and copy a secret key from Default_Site ([Direct Line](https://learn.microsoft.com/en-us/azure/bot-service/bot-service-channel-connect-directline)).
   - Add Microsoft Teams and Apply ([Teams channel](https://learn.microsoft.com/en-us/azure/bot-service/channel-connect-teams)).
   - Add Slack, in the 4.4 workspace, following [Microsoft's Slack page](https://learn.microsoft.com/en-us/azure/bot-service/bot-service-channel-connect-slack).
4. Add the bot to the Teams `vantiq-tests` channel and to Slack's `#vantiq-tests`, and send it one message from each.

**Secrets in `AssetReusability_Test2`:**

| Secret | Value |
|---|---|
| `com.vantiq.accel.notify.BotAppSecret` | The client secret |
| `com.vantiq.accel.notify.BotDirectLineSecret` | The Direct Line secret key |

**Configuration we apply:**

- The Hub: `chatbotActive: true, botAppId: "<App ID>"`.
- Alert-to-Action: `approvalChannel: "teams"`, `approver: "<your 29:... id>"` and `approvalTarget: "<channel>"`.

### 5.2 GitHub personal access token

**Unlocks:** the MCP tool policy with a token, against GitHub's remote MCP server. The server marks its write tools with annotations, which tests how the kit spots write tools. See [6.7](#67-mcp-tool-policy-against-real-servers).

**Steps:**

1. On a personal GitHub account, create a fine-grained token limited to one public repository you own.
2. Give it the Issues permission, read-only, and an expiry of 7 to 30 days.
3. Create the Secret.

GitHub's server takes the token as a bearer header for any plan ([GitHub](https://docs.github.com/en/copilot/how-tos/provide-context/use-mcp/set-up-the-github-mcp-server)). We'd register `https://api.githubcopilot.com/mcp/x/issues`, which limits the server to the issues toolset ([GitHub](https://github.com/github/github-mcp-server/blob/main/docs/remote-server.md)).

**Secret:** any name you choose. The kit takes the name in `registerServer`'s `tokenSecret`; its README's example is `JiraMcpToken`. Write the name on the checklist.

### 5.3 Twilio

**Unlocks:** the Hub's `sms` channel, the last part of O7.

**A trial won't do.** It's free, needs no card and gives 100 messages for 30 days ([Twilio](https://www.twilio.com/docs/usage/trials)). But:

- It sends only to up to five verified US numbers.
- It sends from shared trial numbers you don't choose.
- Its message body must be one of Twilio's preset templates; your own text is allowed only after an upgrade ([Twilio](https://www.twilio.com/docs/usage/trials/try-out-sms)).

The Hub sends its own text from the number in `twilioFromPhone`, so a useful test needs:

- an upgraded, paid account;
- a number of your own;
- for US recipients, a verified toll-free number or an A2P 10DLC registration, which takes days ([Twilio](https://www.twilio.com/docs/usage/tutorials/how-to-use-your-free-trial-account)).

That spend needs approval.

**Write down:** the Account SID and the sending number.

**Secret in `AssetReusability_Test2`:**

| Secret | Value |
|---|---|
| `com.vantiq.accel.notify.TwilioAuthToken` | The Auth Token |

**Configuration we apply:** `smsActive: true, twilioAccountSid: "<SID>", twilioFromPhone: "<+1...>"`.

### 5.4 Salesforce Developer Edition with Agentforce

**Unlocks:** the outside-agents recipe's Agentforce route over the Agent API.

**Caveats:**

- The org is free ([Salesforce](https://developer.salesforce.com/free-trials)).
- It may be ended after 45 days without a sign-in, and it's limited to 150 model requests an hour ([Salesforce Help](https://help.salesforce.com/s/articleView?id=xcloud.overview_developer_edition_agentforce_datacloud.htm)).
- Agent API calls consume credits ([considerations](https://developer.salesforce.com/docs/ai/agentforce/guide/agent-api-considerations.html)), and no page states a Developer Edition allowance. No page says the Agent API works from a Developer Edition at all, so the test may stop at the first call.

**Steps** ([Agent API: get started](https://developer.salesforce.com/docs/ai/agentforce/guide/agent-api-get-started.html)):

1. Sign up for the Developer Edition with Agentforce.
2. Create and activate an agent that isn't of the "Agentforce (Default)" type.
3. Create an External Client App:
   - OAuth scopes `api`, `chatbot_api`, `sfap_api`, `refresh_token` and `offline_access`.
   - Client credentials flow on, and JWT-based access tokens for named users on.
   - The secret requirement off for the web server and refresh token flows, and PKCE off.
   - On the Policies tab, client credentials enabled, with a Run As user that has at least API Only access.
4. Copy the consumer key and secret, your My Domain URL, and the agent's id (`0Xx...`).

**Secret in `AssetReusability_Test2`:**

| Secret | Value |
|---|---|
| `com.example.outside.SalesforceClientSecret` | The consumer secret |

The name is the recipe's. For this test we deploy the recipe under its own package, `com.example.outside`, so its names apply as written, and delete it afterwards.

### 5.5 Copilot Studio

**Unlocks:** the outside-agents recipe's Copilot Studio route over Direct Line.

**Why we'd skip it unless a licensed environment already exists:**

- Copilot Studio needs a work account, so it lives in Vantiq's tenant ([Microsoft](https://learn.microsoft.com/en-us/microsoft-copilot-studio/requirements-licensing)).
- Direct Line needs a published agent ([Microsoft](https://learn.microsoft.com/en-us/microsoft-copilot-studio/publication-connect-bot-to-custom-application)), and a trial agent can't be published ([licensing](https://learn.microsoft.com/en-us/microsoft-copilot-studio/requirements-licensing-subscriptions)). So a trial alone probably can't be reached. That's our reading of the two pages; neither says it in one sentence.
- A license costs $200 a month for 25,000 Copilot Credits, or pay-as-you-go through Azure ([pricing](https://www.microsoft.com/en-us/microsoft-365-copilot/pricing/copilot-studio)).

**Steps, if you go ahead:** publish an agent, then copy Secret 1 from Settings > Security > Web channel security ([Microsoft](https://learn.microsoft.com/en-us/microsoft-copilot-studio/configure-web-security)).

**Secret in `AssetReusability_Test2`:**

| Secret | Value |
|---|---|
| `com.example.outside.CopilotDirectLineSecret` | The web channel secret |

### 5.6 ServiceNow instance with Now Assist

**Unlocks:** the outside-agents recipe's ServiceNow route, which calls a ServiceNow AI agent over A2A. You can't create this one. It needs:

- Yokohama Patch 11 or later, or Zurich Patch 4 or later;
- Now Assist AI Agents 6.0 or later;
- a Now Assist entitlement ([Set up A2A](https://www.servicenow.com/docs/r/intelligent-experiences/set-up-google-a2a.html)).

Ask whoever owns the ServiceNow relationship, or the design partner the backlog names, for an instance where we can do the following:

- Turn on "Allow third party access to ServiceNow AI agents" in settings, and "Allow third-party to access this AI agent" on one agent.
- Create an OAuth entry with auth scope `a2aauthscope`. ServiceNow's page spells it `a2authscope` once, so use the name the instance lists.
- Or create an API key for the header `x-sn-apikey`.

**Secrets in `AssetReusability_Test2`** (the recipe's names):

| Secret | Value |
|---|---|
| `com.example.outside.ServiceNowClientSecret` | The OAuth client secret |
| `com.example.outside.ServiceNowApiKey` | Or the API key |

## 6. The live tests

We run these in `AssetReusability_Test2`.

- **The lock.** Every install or reconfiguration happens under the `.locks/test2-install` lock, taken in a step of its own before the install.
- **No uninstalls.** An uninstall also removes the dependencies nothing else uses, with their data (A17).
- **What you do on test day.** Set aside about 30 minutes: answer approval emails, move a ticket in ServiceNow and in Jira, and run the MCP clients.
- **B24 is fixed.** From 2 to 13 November, GenAI flows compiled on this server failed (FINDINGS B24). Build `3aff8d0` fixed it, so assets with GenAI flows can be reinstalled and no test below waits on it.

**Model spend.** OpenAI spend is capped at $5 in total, and about $2.10 is spent. This whole kit adds under $0.20:

| Test | OpenAI spend |
|---|---|
| ITSM ticket actions, the Hub, the MCP short-name shim, outside agents | None. Vendor-side agents use their own credits. |
| Alert-to-Action loop | About $0.03 |
| MCP tool policy against real servers | Up to $0.10 |
| Email-triage recipe | Under $0.01 |

### 6.1 Governed ITSM ticket actions on ServiceNow

**Runs now.** Accounts: 4.1, and 4.2 for the approval.

1. **Dry run.** Reconfigure with `testMode: true`, run `healthCheck`, raise once, and read `MockRequest`: that's exactly what would be sent.
2. **Live, basic auth.** Reconfigure with `testMode: false`. `healthCheck` must be healthy after one real read of the incident table.
3. **Raise one ticket.**
   - The key is `ticketKey("live-test", "LT-PUMP-1", "HIGH_VIBRATION")`.
   - The approval comes from the Hub: you get an email and reply `APPROVE`.
   - In the instance, check:
     - one incident, with `correlation_id` holding the key and `correlation_display` reading `Vantiq`;
     - urgency and impact matching the severity;
     - the number and URL the asset returned.
4. **Repeat the raise.** It returns `created: false`, and no second incident appears.
5. **Add notes.** `addNote` with `internal: true` becomes a work note, and with `false` an additional comment.
6. **Reference field.** Raise one ticket with the assignment group's sys_id and one with its name. Which forms ServiceNow accepts for a reference field is untested.
7. **Status sync.** You set the incident to Resolved, then Closed. `syncNow` publishes `TicketChanged` for each (`resolved`, then `closed`), and the key is free again.
8. **A deleted ticket.** You delete a second test incident. The next sync records a `syncError` rather than closing the ticket, as the README promises for an HTTP 404.
9. **OAuth.** Reconfigure with `serviceNowAuth: "oauth"`, then `healthCheck`, one raise and one note.
   - This is the platform's client-credentials fetch with the token endpoint as the OAuth source's `uri`.
   - It also answers the outside-agents recipe's open question about that `uri`.

**What it proves:**

- Credentials, ACLs and business rules on a real instance.
- The response shapes the emulator assumed.
- The state mapping (6 is Resolved).
- OAuth client credentials.

**Still out of scope:**

- Pushes from ServiceNow; the asset polls.
- A customer's hardened ACLs, and tables other than `incident`.
- The two custom-adapter paths in the backlog: a duplicate create after a claim takeover, and an adapter that throws a `.retryable` error.

### 6.2 Governed ITSM ticket actions on Jira

**Runs now.** Account: 4.3.

1. **Dry run, then live.** `healthCheck` reads the project.
2. **Raise one ticket.** One issue with the key as a label, the priority by name, and the description in Atlassian Document Format.
3. **Repeat the raise.** No second issue.
4. **Add notes.** An internal note must stay agent-only: it carries the `sd.public.comment` property, which Atlassian documents in a KB article but not in the v3 API reference ([Atlassian KB](https://support.atlassian.com/jira/kb/a-customer-notification-was-sent-from-an-internal-comment-added-to-a-jsm-ticket/)). A public note must be visible to the customer.
5. **Status sync.** You move the issue to Done. The sync reports `closed`.

**What it proves:**

- Token auth against the site URL.
- The issue type and create-screen fields.
- Your priority names.
- The `search/jql` lookup ([search](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-search/)).
- The status-category mapping.

**Still out of scope:**

- Jira webhooks; the asset polls.
- Custom fields and workflows other than the template's.

### 6.3 Reliable outbound delivery: sends

**Runs now.** The Hub has no GenAI flows. Accounts: 4.2, 4.4, 4.5.

1. **Reinstall the Hub** with email, Slack and Teams active and `testMode: false`. `healthCheck` must list all three in `readyChannels`.
2. **Email.**
   - Send to your vantiq.com address. The delivery log must say `sent`, and the message must arrive.
   - Send one mail through the email source itself to `Jane Doe <your address>`, then read the To header. That settles the README's open question on display names.
3. **Slack.**
   - Post to the channel ID, to `#vantiq-tests`, and to your member ID.
   - Post to a channel that doesn't exist. It must count as a permanent failure, with no retries.
4. **Teams.** Send one `notify` with no recipients, and one with a `data.card` of our own. Both must arrive as cards in the channel.
5. **Broadcast.** One `broadcast` over all three channels, under one `notificationId`.
6. **Push, optional.** If you sign in to the Vantiq mobile app as your Test2 user, we add `pushActive: true` and send you one push.
7. **Afterwards.** Reinstall with today's configuration, which has every channel off.

**What it proves:** O7 for email, Slack and Teams. SMS stays open until 5.3.

**Still out of scope:**

- Two retries racing for one delivery.
- Twilio's error shapes.
- Teams card buttons; the Hub posts text.

### 6.4 Reliable outbound delivery: email approvals

**Runs now.** Account: 4.2.

1. **Ask for an approval.** `requestApproval` on `email`, with your vantiq.com address as approver. You get a mail from the test mailbox with `[APR-XXXXXX]` in the subject.
2. **Answer it.** Reply `APPROVE` from Outlook. Within about a minute (`imapPollingInterval`), the approval must be `approved`, `ApprovalDecided` must be published, and you must get a confirmation mail.
3. **Replies that must not count:**
   - from another address: `notApprover`;
   - a second reply after the decision: `duplicate`;
   - an HTML-only reply with quoted history: the quote must be ignored.
4. **Mailbox state.** The reply must show as read in Gmail.

**What it proves:**

- IMAP polling through the block the Hub's generator writes. The README says port 993 with TLS, but the generator sets no port, so this test settles it.
- Reply parsing from a real mail client.
- The From match.

**Still out of scope:**

- Teams and Slack approvals (5.1).
- Spoofing protection, which belongs to the mail servers (SPF, DKIM, DMARC).

### 6.5 Alert-to-Action, the whole loop to a real ServiceNow ticket

**Runs now.** Accounts: 4.1, 4.2.

**Setup:**

- ITSM ticket actions stay on ServiceNow, basic auth (6.1), and the Hub keeps email active (6.3).
- We change Alert-to-Action's configuration by updating its `system.assemblyconfigs` record by name. Its overlays touch only the VAIL `settings` procedures, not `triageFlow`, so it needs no reinstall:

  ```
  {approver: "<your vantiq.com address>", escalationApprover: "<your vantiq.com address>",
   technicians: ["<your vantiq.com address>"], technicianChannel: "email", approvalChannel: "email",
   escalateAfterSeconds: 300}
  ```

**Steps:**

1. **Open an incident.** We add a `MonitoredAsset` row for `LT-PUMP-1` and publish an `Alert`. One incident opens, `awaitingApproval`, and you get the approval mail.
2. **Approve it.** You reply `APPROVE`. One incident appears in ServiceNow, and the technician mail reaches you.
3. **Close it.** You resolve the incident in ServiceNow. Within one sync (5 minutes), the Vantiq incident and its collaboration close.
4. **Other paths:**
   - a second alert while the incident is open: a repeat-alert mail, and no second ticket;
   - a rejection;
   - an escalation, by not answering for 5 minutes.
5. **Afterwards.** Back to the `example.com` addresses Test2 has today.

The real ticket carries the agent's diagnosis. If the model call fails, triage falls back to "needs a manual diagnosis" at severity 3 and the ticket says so.

**What it proves:** the flagship loop with real systems: a real email approval, a real ServiceNow ticket, and closure from a real status change.

**Still out of scope:**

- The AI evaluation. Run 6, the last, missed one of four thresholds by one case (the asset's README has the numbers).
- Chat approvals (5.1).
- Four paths in the backlog: the escalation's failed cancel, withdrawing an interrupted incident, the blocked path of label screening, and the non-numeric severity fallback.

### 6.6 MCP short-name shim with real clients

**Runs now, and you run it.** Account: 4.6.

The server is `com.vantiq.accel.mcptest.EchoToolsMcp` in Test2. It has the tools `echo` and `namespaceInfo`, the resource `com/vantiq/accel/mcptest/guide.md`, and the prompt `summarize`.

1. **Claude Code.** Ask it to call `echo` with "live test" and then `namespaceInfo`, read the guide resource, and run the `summarize` prompt.
2. **VS Code with Copilot.** Put `.vscode/mcp.json` in a scratch folder outside this repository, in the `inputs` form from `CLIENT_SETUP.md` section 5, then repeat in agent mode.
3. **Cursor.** Put the entry in `~/.cursor/mcp.json` with `${env:VANTIQ_TOKEN}`, then repeat.
4. **For each client, note:**
   - whether it connected;
   - the tool names it shows;
   - whether it asked before running `echo`, which is marked `readOnlyHint: true`;
   - any error, word for word.
5. **Our part.** With the same user-profile token, we check that `exposeService` is refused (security finding 4).

Claude Desktop's custom connector needs either the request-headers beta or the `mcp-remote` bridge. The bridge needs Node, which isn't on this machine's PATH, so it's optional.

**What it proves:** O6. It shows what real clients send to Vantiq's endpoint, and whether the client setup and troubleshooting pages hold.

**Still out of scope:**

- JetBrains and Visual Studio.
- A client that speaks only MCP 2026-07-28; none is known.

### 6.7 MCP tool policy against real servers

**Runs now.** `registerServer` writes seven GenAI procedures per server, which this build compiles and runs. The asset is frozen under the program plan, so this test waits for a sponsor, not for the platform.

1. **Register Microsoft Learn's server.** `registerServer` with `https://learn.microsoft.com/api/mcp` and no token; the server needs no sign-in and has three tools ([Microsoft](https://learn.microsoft.com/en-us/training/support/mcp)). Then:
   - `listServers` and the tool pins;
   - three `_ask` questions;
   - the audit records;
   - a scheduled tool check over a few days, to see whether a real server's definitions drift.
2. **Optional, with 5.2.** Register GitHub's issues toolset. Write tools must show `stateChanging: true` from the server's annotations, and `_ask` told to create an issue must be denied by the policy. We don't run `_askWrites` against a real server.

ServiceNow's own MCP server isn't a candidate. It accepts only OAuth with a person signing in ([MCP Server Console FAQ](https://www.servicenow.com/community/now-assist-articles/mcp-server-console-faq/ta-p/3550125), ServiceNow staff), which the kit doesn't do, and it depends on Now Assist.

**Spend:** at most four model calls per `_ask`, up to $0.10 in all.

**What it proves:** the kit against an outside server's real catalog, with the token in saved configuration to a non-Vantiq host.

**Still out of scope:** servers that need OAuth sign-in, and one ask flow over several servers (a kit limit).

### 6.8 Outside-agents recipe

**Runs now, for whichever vendors exist.** We deploy the recipe under `com.example.outside` and delete it afterwards.

- **ServiceNow A2A.** Blocked until 5.6 exists. The PDI covers only the OAuth source pattern (6.1, step 9).
- **Agentforce (5.4):**
  - a session, then two messages with `sequenceId` 1 and 2;
  - the `Inform` replies;
  - ending the session with `DELETE`;
  - `Failure` and `SessionEnded` handling, if they occur.
- **Copilot Studio (5.5):**
  - posting a message and polling for the answer;
  - the `replyToId` match and the quiet-poll rule;
  - a hand-off, if the agent has one.

**What it proves:** items 1 to 5 of the recipe's unverified list, for those vendors.

**Still out of scope:**

- ServiceNow's push-notification mode.
- The proxy agent skill, which hasn't been run since B24 was fixed.
- The collaboration wiring.
- B19 and B22, which concern Vantiq's own A2A endpoint and need no account.

### 6.9 Email-triage recipe

**Runs now, in two steps.** Account: 4.2, with the optional triage password and labels.

1. **The mailbox.** We deploy the recipe's mailbox source on `imap.gmail.com`, folder `triage`, `postProcess: "move:Processed"`, password `/system.secrets/TriageMailPassword`, together with its rule and log. `classify` is replaced by a fixed category, so this step makes no model call. You send three mails to `<address>+triage@gmail.com`:
   - a plain one;
   - an HTML-only one from Outlook;
   - the same message forwarded again.

   This tests polling, the move to `Processed`, the duplicate check on a real `messageId`, and real `from` headers.
2. **Classification.** The full recipe with Categorize, for under $0.01.

**Still out of scope:**

- Attachments, which need the `documentExpansion` quota (O10).
- An OAuth mailbox.
- The Branch variant.

### 6.10 CMMS work orders recipe

**Out of scope for this kit.** The REST route needs a Maximo Manage or S/4HANA test tenant. The MCP route needs a CMMS MCP server or gateway; 6.7 covers the kit's side of it generically.

## 7. When the tests are done

**We:**

- set ITSM ticket actions back to `{}`;
- reinstall the Hub with today's configuration (every channel off);
- set Alert-to-Action back to the `example.com` addresses;
- delete every scratch resource and tell you.

**You:**

- Revoke the Vantiq access token and remove the MCP entries from your clients.
- Revoke the Jira token, and the GitHub token if you made one.
- Delete the Gmail app passwords, the Slack app and the Teams workflow if we won't re-verify on the next GA build. Keep them if we will: they cost nothing.
- Let the ServiceNow instance lapse, or sign in once every 10 days to keep it.
- Delete the Secrets you no longer need from `AssetReusability_Test2`.
- Cancel anything paid.

## 8. Checklist

Fill this in and send it back. **No passwords, tokens, secrets or webhook URLs: only the values below.**

**Ask IT first**

- [ ] Outside sign-ups with a vantiq.com address (ServiceNow, Atlassian, Slack, Salesforce): ______
- [ ] Personal Gmail account as the test mailbox: ______
- [ ] Teams Workflows webhook that anyone with the URL can trigger: ______
- [ ] Azure Bot (subscription, app registration, Teams custom app upload): ______
- [ ] Paid upgrades (Twilio, Copilot Studio): ______
- [ ] Product's answer on single-tenant Azure Bots with the CHATBOT source: ______

**ServiceNow developer instance (4.1)**

- [ ] Instance URL: https://dev______.service-now.com/  Release: ______
- [ ] Integration user ID: ______ (web service access only, role `itil`)
- [ ] OAuth client ID: ______
- [ ] Assignment group name and sys_id (optional): ______
- [ ] Secret `com.vantiq.accel.itsm.ServiceNowPassword` created in `AssetReusability_Test2`
- [ ] Secret `com.vantiq.accel.itsm.ServiceNowClientSecret` created in `AssetReusability_Test2`

**Test mailbox (4.2)**

- [ ] Gmail address: ______
- [ ] Test mail exchanged with vantiq.com both ways, nothing left in quarantine
- [ ] Secret `com.vantiq.accel.notify.EmailPassword` created
- [ ] Optional: Secret `TriageMailPassword` created; labels `triage` and `Processed` and the `+triage` filter set up

**Jira (4.3)**

- [ ] Site URL: https://______.atlassian.net/  Account email: ______
- [ ] Project key: ______  Issue type: ______
- [ ] `labels` on the create screen: yes / no.  `priority`: yes / no.  Priority names: ______
- [ ] Token expiry date: ______
- [ ] Secret `com.vantiq.accel.itsm.JiraApiToken` created

**Slack (4.4)**

- [ ] Workspace URL: ______
- [ ] Channel name and ID: ______
- [ ] Your member ID: ______
- [ ] Secret `com.vantiq.accel.notify.SlackBotToken` created

**Teams (4.5)**

- [ ] Team and channel: ______
- [ ] Secret `com.vantiq.accel.notify.TeamsWebhookUrl` created, or the IDE refused the URL's length: ______

**Vantiq token and MCP clients (4.6)**

- [ ] Token name: ______ (user profile in Test2, plus `expandedUser` in `system`)
- [ ] `VANTIQ_TOKEN` set; `/mcp` in Claude Code shows `echo` with two tools
- [ ] Other clients you'll use on test day: VS Code with Copilot / Cursor / Claude Desktop

**Later and optional (section 5)**

- [ ] Azure Bot: App ID ______, tenant ID ______; Secrets `com.vantiq.accel.notify.BotAppSecret` and `com.vantiq.accel.notify.BotDirectLineSecret` created
- [ ] GitHub token: Secret name ______, repository ______, expiry ______
- [ ] Twilio: Account SID ______, sending number ______; Secret `com.vantiq.accel.notify.TwilioAuthToken` created
- [ ] Salesforce: My Domain URL ______, agent id ______, consumer key ______; Secret `com.example.outside.SalesforceClientSecret` created
- [ ] Copilot Studio: agent name ______; Secret `com.example.outside.CopilotDirectLineSecret` created
- [ ] ServiceNow with Now Assist: who can provide one: ______

**Test day**

- [ ] Dates you can answer approval mails, wake the ServiceNow instance and run the MCP clients: ______
- [ ] Optional: Vantiq mobile app signed in as your Test2 user, for the push test
- [ ] Steps that didn't match your screen: ______
