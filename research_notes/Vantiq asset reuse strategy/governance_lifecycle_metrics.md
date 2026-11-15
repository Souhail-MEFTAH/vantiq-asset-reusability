# Governance, Lifecycle, Quality and Measurement Practices for Reusable Software Asset Programs

Research date: October 2026. Ages of older sources are flagged inline. Several key sources (Morisio et al. 2002, Poulin 1997) are 24-29 years old and are cited for durable principles only, not current benchmarks.

## 1. What lifecycle and maturity models are used for reusable assets?

### Takeaway
Mature programs use a small number of explicit, evidence-gated stages: entry is cheap, promotion needs proof of adoption plus governance and security evidence, and "archived" is a formal end state. The common pattern is CNCF's sandbox to incubating to graduated to archived, Apache's incubator with a self-assessment maturity model, and Backstage's three-value catalog lifecycle (experimental / production / deprecated) with a mandatory single owner. InnerSource Commons supplies an organisation-level maturity model scored 0-3 across four dimensions, rather than a per-asset lifecycle.

### Cited Findings
**CNCF (vendor-neutral foundation, current practice)**
- CNCF has four maturity levels: Sandbox, Incubating, Graduated and Archived. Sandbox projects are "expected to undergo significant changes, including breaking changes". Incubating projects show "a slower rate of change, with fewer breaking changes and more stable, versioned APIs". Graduated projects have adopters who have "demonstrated their production-readiness". Archived projects are "inactive or low activity projects that are no longer supported by the TOC" — [CNCF TOC process README](https://github.com/cncf/toc/blob/main/process/README.md)
- Sandbox entry is by issue form, reviewed roughly every two months. Incubation and Graduation require these steps: an application with evidence, completeness triage (incomplete applications are moved to "Not Ready"), a TOC sponsor, a due-diligence PR, interviews with 5-7 adopters, one week of internal comment, two weeks of public comment, and a 2/3 supermajority TOC vote. Projects should plan for "at least 3 months", and the FAQ estimates 5-15 months — [CNCF TOC process README](https://github.com/cncf/toc/blob/main/process/README.md)
- Graduation **requires** the following:
  - a discoverable security-reporting process and access-control enforcement such as 2FA;
  - documentation of who triages security reports;
  - a security self-assessment;
  - a **third-party security review**;
  - an **OpenSSF Best Practices passing badge**. Silver or gold is only suggested.
  - maintainers "from at least 2 organizations that demonstrates survivability";
  - a documented maintainer lifecycle (onboarding, offboarding, emeritus);
  - a public adopters list with adoption level, and use by "at least 3 independent + indirect/direct adopters", verified by the TOC at "production use for graduation, dev/test for incubation";
  - a public RELEASES.md covering platform support duration and stable, unstable and security tagging;
  - a "History of regular, quality releases";
  - a public roadmap, architecture documentation, and documented integrations and compatibility.

  — [CNCF graduation application template](https://github.com/cncf/toc/blob/main/.github/ISSUE_TEMPLATE/template-graduation-application.md)
- The graduation template does not mention SBOMs or supply-chain requirements — [CNCF graduation application template](https://github.com/cncf/toc/blob/main/.github/ISSUE_TEMPLATE/template-graduation-application.md)

**Apache Software Foundation**
- The Apache Project Maturity Model has seven dimensions: Code (CD), Licenses and Copyright (LC), Releases (RE), Quality (QU), Community (CO), Consensus Building (CS) and Independence (IN). It also has a Trademark and Branding section. Notable items:
  - RE50: "The project documents a repeatable release process".
  - RE30: releases are signed or have digests.
  - QU20: a "very high priority on producing secure software".
  - QU30: a "secure and private channel to report security issues".
  - QU40: backward compatibility is prioritised and incompatible changes are documented.
  - QU50: the project responds to bug reports in a timely manner.

  — [Apache Project Maturity Model](https://community.apache.org/apache-way/apache-project-maturity-model.html)
- The model is explicitly "a guide; it is not a requirements document". Podlings mostly use it to self-assess before graduation. It has no staged levels: a mature project meets all elements. QU10 accepts that "Various levels of quality and maturity for various modules are natural and acceptable" — [Apache Project Maturity Model](https://community.apache.org/apache-way/apache-project-maturity-model.html)

**Backstage software catalog (internal developer portal)**
- `spec.lifecycle` is **required** on Component and API entities. Its well-known values are:
  - `experimental`: "an experiment or early, non-production component, signaling that users may not prefer to consume it";
  - `production`: "an established, owned, maintained component";
  - `deprecated`: "at the end of its lifecycle, and may disappear at a later point in time".

  The catalog accepts any value, but warns "an organization should take great care" — [Backstage descriptor format](https://backstage.io/docs/features/software-catalog/descriptor-format)
- `spec.owner` is **required**. It names "the singular entity (commonly a team) that bears ultimate responsibility for the component". It is display-only and must not be used to assign runtime authorisation — [Backstage descriptor format](https://backstage.io/docs/features/software-catalog/descriptor-format)

**InnerSource Commons maturity model (organisation-level)**
- The model scores sub-areas from 0 to 3. It does not use CMM-style Initial/Managed/Defined levels. It has four dimensions:
  - Transparency: plans and products, development process and tools, decisions, helpful resources, stories.
  - Collaboration: feedback channels, leadership, organisational structure, contribution.
  - Community: sharing policies, feeling part of the organisation.
  - Governance: rewards, monitoring policies, support and maintenance, culture, InnerSource roles.

  Culture ranges from "Silos" (CL-0) to "Activist" (CL-3). The pattern is marked "Structured", was drafted in September 2019 (about 7 years old), and lists Entelgy, Zylk, Bitergia, Airbus and Adyen as known instances — [InnerSource Patterns: Maturity Model](https://patterns.innersourcecommons.org/p/maturity-model)

### Inferences
- Across all four models, promotion is gated on **evidence of real adoption** (CNCF adopter interviews and production verification) and **survivability** (maintainers from two or more organisations, a documented maintainer lifecycle), not just code quality. An internal asset catalog can mirror this. For example, an asset cannot move from "incubating" to "GA/certified" until it has N independent reuses, including at least one in production, and a named owning team plus a backup.
- A practical internal lifecycle combines Backstage's three required values with CNCF-style gates: idea/proposal → experimental/sandbox → incubating/beta → production/GA → deprecated → archived. This keeps the label set small, as Backstage does, while defining explicit exit criteria for each stage, as CNCF does.
- The Apache model shows that a self-assessment checklist is useful even when it is not mandatory. A lightweight scored self-assessment, such as the InnerSource 0-3 scales, lets asset teams find gaps before a formal review.

### Gaps
- I did not retrieve the Apache Incubator's own graduation policy text (for example, its committer-diversity rules); only the maturity model was reviewed.
- I did not retrieve the CNCF Sandbox and Incubation application templates in full. Only the Graduation template was read.
- I found no published per-asset lifecycle from a commercial "accelerator" or "solution asset" catalog that uses idea → incubating → beta → GA → deprecated with documented exit criteria.

## 2. How do programs define support and certification tiers?

### Takeaway
Vendor catalogs converge on three or four tiers: (1) vendor-owned and supported ("Official" or "Certified"), (2) partner-built but vendor-verified or reviewed, (3) vendor-curated reference content that is tested but explicitly unsupported ("Validated" or "Guidance"), and (4) community or as-is content. Each tier's badge maps to a specific review depth: self-attestation, automated scan, manual review, or independent audit. Higher tiers carry recurring re-review on new versions, new platform releases or annually.

### Cited Findings
**Red Hat Ansible (closest analog to vendor-run accelerator catalogs)**
- **Certified Content** is supported by Red Hat and follows a documented release strategy with semantic versioning. Partner-certified collections are supported through TSANet: Red Hat transfers collection-specific issues to the collection owner — [Red Hat Ansible Certified Content FAQ](https://access.redhat.com/articles/4916901)
- **Validated Content** provides expert-led guidance, usually as roles or playbooks meant to be customised. It is "curated and fully tested by Red Hat to work in production environments" but is **not supported** and "not subject to any support requirements", because it is designed for customisation — [Red Hat Ansible Certified Content FAQ](https://access.redhat.com/articles/4916901); [Red Hat Ansible content collections](https://www.redhat.com/en/technologies/management/ansible/content-collections)
- Community content on Ansible Galaxy is outside both programs. It is community-supported only and lacks the same security assurances — [Red Hat Ansible content collections](https://www.redhat.com/en/technologies/management/ansible/content-collections)

**HashiCorp Terraform Registry**
- Provider tiers:
  - **Official**: "owned and maintained by HashiCorp".
  - **Partner Premier**: partners who meet additional "partner premier requirements".
  - **Partner**: "written, maintained, validated and published by third-party companies against their own APIs". Partners must join the HashiCorp Technology Partner Program.
  - **Community**: published by individual maintainers or groups.
  - **Archived**: former Official or Partner providers no longer maintained, archived when "an API is deprecated or interest was low".

  — [Terraform Registry: Providers](https://developer.hashicorp.com/terraform/registry/providers)

**Microsoft 365 App Compliance Program (apps, add-ins and agents)**
- There are three escalating levels:
  - **Publisher Attestation**: a self-assessment of security, data handling and compliance, published on a dedicated page. "Most attestations can be completed in one hour or less".
  - **ACAT**: the App Compliance Automation Tool, which automates evidence collection and produces daily compliance reports.
  - **Microsoft 365 Certification**: "a yearly independent audit that includes penetration testing and reviews of data handling, privacy, and security practices" against controls based on SOC 2, PCI DSS and ISO 27001. It covers application security, operational security, and data handling, security and privacy. The audit is contracted with Claranet.

  Certified and attested apps get badges, filters and consent-prompt signals in storefronts and admin centres. The page was updated in August 2026 — [Microsoft 365 App Compliance Program overview](https://learn.microsoft.com/en-us/microsoft-365-app-certification/overview)
- The program explicitly covers **agents** (Copilot and Teams), and certification "may be required for apps to be enabled within a Microsoft tenant" — [Microsoft 365 App Compliance Program overview](https://learn.microsoft.com/en-us/microsoft-365-app-certification/overview)

**Salesforce AppExchange security review**
- Managed packages and Platform/Marketing Cloud API solutions must pass security review before AppExchange listing. The publisher submits the solution, test environments and documentation, pays the fee, and fixes and resubmits if issues are found — [Salesforce ISVforce Guide v244: security review fees](https://developer.salesforce.com/docs/atlas.en-us.244.0.packagingGuide.meta/packagingGuide/security_review_fees.htm); [ISVforce Guide v244: complete the review cycle](https://developer.salesforce.com/docs/atlas.en-us.244.0.packagingGuide.meta/packagingGuide/security_review_complete_the_review_cycle.htm)
- **Fee conflict.** The v244 guide states that the fee is waived for free solutions, and that the initial review, resubmissions and periodic re-reviews cost $999 for paid and freemium solutions. A new version of an approved solution is free — [ISVforce Guide v244](https://developer.salesforce.com/docs/atlas.en-us.244.0.packagingGuide.meta/packagingGuide/security_review_fees.htm). Older guides (v226/v230) state $2,700 upfront ($2,550 review plus $150 listing) — [ISVforce Guide v230](https://developer.salesforce.com/docs/atlas.en-us.230.0.packagingGuide.meta/packagingGuide/security_review_fees.htm). The 2017 price increase was reported in the press — [InfoWorld, 2017](https://www.infoworld.com/article/2193561/update-salesforce-com-to-impose-massive-fee-hike-for-app-store-security-review.html). The current figure should be confirmed with Salesforce.
- Older guides say a report typically arrives 3-4 weeks after initial submission — [ISVforce Guide v230 review cycle](https://developer.salesforce.com/docs/atlas.en-us.230.0.packagingGuide.meta/packagingGuide/security_review_complete_the_review_cycle.htm)
- Takeaway for program design: periodic re-reviews exist even for approved listings — [ISVforce Guide v244](https://developer.salesforce.com/docs/atlas.en-us.244.0.packagingGuide.meta/packagingGuide/security_review_fees.htm)

**ServiceNow Store (community and secondary sources only)**
- Store listing requires certification. Submissions go through the Store Publisher Portal, where a "draft complete" app enters a technical **App Review** and a separate marketing **Listing Review** — [ServiceNow Community post](https://www.servicenow.com/community/product-launch-forum/how-to-publish-app-on-serrvicenow-store/m-p/3565672)
- Recertification is required for new app versions with code changes, and can apply for newer ServiceNow platform releases — [ServiceNow App Publisher blog: recertify with code changes](https://www.servicenow.com/community/app-publisher-blog/how-to-recertify-your-certified-application-with-code-changes/bc-p/2457098)
- A vendor describes the review as covering functional, security and documentation checks, including how the app interacts with the platform. This is a vendor blog and not authoritative — [AlertOps blog](https://alertops.com/blogs/certified-servicenow-store-app/)

**AWS Solutions Library (vendor-run asset catalog)**
- The library separates three content types:
  - **AWS Solutions**: ready-to-deploy assemblies of services, code and configuration.
  - **Partner Solutions**: partner software, SaaS or managed services.
  - **Guidance**: prescriptive architecture diagrams, sample code and technical content.

  — [AWS Solutions Library](https://aws.amazon.com/solutions/cross-industry)

### Inferences
- A recurring design is to separate **"tested"** from **"supported"**. Red Hat Validated Content is production-tested but unsupported, and AWS separates deployable Solutions from Guidance. A vendor accelerator catalog can adopt a similar split:
  - **Certified**: product-supported, with an SLA, semver and release-compatibility commitments.
  - **Validated or Reference**: tested on the current platform release and owned by a named team, but supplied as-is for customisation.
  - **Community, Field or Sample**: as-is, with no guarantees.
- Badge depth should scale with risk. Microsoft's ladder (self-attestation → automated evidence → annual third-party audit) is a template for making the cheap tiers easy and reserving costly review for assets that handle sensitive data or run in production.
- Every program reviewed ties certification to **re-review triggers**: new versions (ServiceNow, Salesforce), new platform releases (ServiceNow) or annual audits (Microsoft). Certification that never expires is not common practice.

### Gaps
- I could not retrieve ServiceNow's official certification checklist ("Guide to getting your App Certified"). Its claims rest on community and vendor posts.
- I did not retrieve Microsoft commercial marketplace or Partner Center "solution validation" criteria beyond the Microsoft 365 App Compliance overview.
- I did not retrieve the HashiCorp Partner Premier requirements or Docker Verified Publisher criteria.
- The exact AWS disclaimer text distinguishing support for Guidance from AWS Solutions was not found.

## 3. What quality and security gates are standard (tests, scanning, SBOM/SLSA/Scorecard, secrets, AI evals, documentation)?

### Takeaway
The current baseline combines four things:
- **Automated repository-hygiene scoring.** OpenSSF Scorecard has 20 checks: branch protection, code review, CI tests, SAST, pinned dependencies, SBOM, signed releases, vulnerabilities, token permissions and others.
- **Build provenance.** SLSA Build L1-L3. SLSA v1.0 is now retired in favour of v1.2.
- **Security-reporting process and audit for the top tier.** CNCF graduation requires these, and Microsoft requires an annual independent audit with a penetration test.
- **AI assets.** These add pre- and post-deployment red-teaming and evaluation against GenAI-specific risk taxonomies: OWASP LLM Top 10 2025, OWASP Agentic Top 10 2026 and NIST AI 600-1.

### Cited Findings
**OpenSSF Scorecard (automated, scored 0-10 per check)**
- It has 20 checks:
  - **Critical**: Dangerous-Workflow, Webhooks.
  - **High**: Binary-Artifacts, Branch-Protection, Code-Review, Dependency-Update-Tool, Maintained, Signed-Releases, Token-Permissions, Vulnerabilities (via OSV).
  - **Medium**: Fuzzing, Packaging, Pinned-Dependencies, SAST, SBOM, Security-Policy.
  - **Low**: CI-Tests, CII-Best-Practices, Contributors, License.

  The CII-Best-Practices check scores gold as 10, silver 7, passing 5 and in-progress 2 — [OpenSSF Scorecard checks](https://github.com/ossf/scorecard/blob/main/docs/checks.md)
- The **Maintained** check, which looks for recent commits and issue activity, is a direct automated signal for stale assets — [OpenSSF Scorecard checks](https://github.com/ossf/scorecard/blob/main/docs/checks.md)

**SLSA (supply-chain build provenance)**
- Build L0 has no guarantees.
- Build L1: provenance exists and is distributed. It catches release mistakes but is "trivial to bypass or forge".
- Build L2: the build runs on a hosted platform with signed provenance, which protects against post-build tampering.
- Build L3: the build is hardened, isolated between runs, and signing secrets are inaccessible to user build steps. This protects against tampering during the build, including insiders and compromised credentials.

The v1.0 page is marked **Retired**, and the site states v1.2 is current — [SLSA v1.0 levels](https://slsa.dev/spec/v1.0/levels)

**Security process gates in foundations**
- CNCF graduation requires:
  - a security policy;
  - documentation of who triages reports;
  - access-control enforcement such as 2FA;
  - a security self-assessment;
  - a third-party security review, with moderate and low findings tracked;
  - an OpenSSF Best Practices passing badge.

  — [CNCF graduation application template](https://github.com/cncf/toc/blob/main/.github/ISSUE_TEMPLATE/template-graduation-application.md)
- Apache asks for a secure, private channel for vulnerability reports and signed releases — [Apache Project Maturity Model](https://community.apache.org/apache-way/apache-project-maturity-model.html)

**Marketplace security gates**
- Microsoft 365 Certification requires an annual independent audit with penetration testing against SOC 2, PCI DSS and ISO 27001-based controls — [Microsoft 365 App Compliance overview](https://learn.microsoft.com/en-us/microsoft-365-app-certification/overview)
- Salesforce requires a security review before listing, with test environments and documentation submitted — [ISVforce Guide v244](https://developer.salesforce.com/docs/atlas.en-us.244.0.packagingGuide.meta/packagingGuide/security_review_fees.htm)

**AI-specific evaluation and red-teaming**
- OWASP Top 10 for LLM Applications 2025 lists:
  - LLM01 Prompt Injection
  - LLM02 Sensitive Information Disclosure
  - LLM03 Supply Chain
  - LLM04 Data and Model Poisoning
  - LLM05 Improper Output Handling
  - LLM06 Excessive Agency
  - LLM07 System Prompt Leakage
  - LLM08 Vector and Embedding Weaknesses
  - LLM09 Misinformation
  - LLM10 Unbounded Consumption

  — [OWASP GenAI: LLM Top 10](https://genai.owasp.org/llm-top-10/)
- The OWASP Top 10 for Agentic Applications 2026 (ASI01-ASI10) was published on 9 December 2025 with contributions from more than 100 experts — [OWASP GenAI announcement](https://genai.owasp.org/2025/12/09/owasp-top-10-for-agentic-applications/). A secondary governance guide says it covers planning, tool use, identity, supply chain, code execution, memory, inter-agent communication, cascading failures, human-agent trust and rogue agents — [Modulos docs](https://docs.modulos.ai/frameworks/owasp-top-10-agentic). The exact titles were not verified against the primary text.
- NIST AI 600-1 (Generative AI Profile, July 2024) is a voluntary companion to the AI RMF. It covers 12 GenAI risks and focuses on governance, content provenance, **pre-deployment testing** and incident disclosure. Secondary summaries say it recommends red-teaming both before and after deployment, and cautions that current pre-deployment testing approaches may be "inadequate, non-systematic" or mismatched to deployment contexts — [Anaconda summary of NIST AI 600-1](https://www.anaconda.com/blog/nist-ai-600-1-generative-ai-profile-guide). The primary document is at nvlpubs.nist.gov (NIST.AI.600-1) and was not fetched.

**Documentation standards**
- CNCF graduation requires documentation of:
  - contribution processes;
  - a public roadmap and the roadmap change process;
  - architecture and design;
  - integrations and compatibility;
  - releases (RELEASES.md).

  — [CNCF graduation application template](https://github.com/cncf/toc/blob/main/.github/ISSUE_TEMPLATE/template-graduation-application.md)
- Backstage requires owner and lifecycle metadata on every catalogued component — [Backstage descriptor format](https://backstage.io/docs/features/software-catalog/descriptor-format)
- Spotify's Soundcheck plugin organises automated "checks" into "levels" within "tracks", fed by fact collectors and filtered to catalog entities, for example production-tagged services. This lets standards be enforced and visualised per asset — [Spotify Soundcheck tracks docs](https://backstage.spotify.com/docs/plugins/soundcheck/core-concepts/tracks)

### Inferences
- A tiered gate model fits the evidence:
  - **Experimental or Sample**: licence, README, owner and lifecycle metadata, and secret scanning.
  - **Validated**: CI tests on the current platform release, SAST, dependency and vulnerability scanning, pinned dependencies, a Scorecard-style score threshold, and a documented compatibility matrix.
  - **Certified**: all of the above, plus signed releases with SLSA L2+ provenance and an SBOM, a security-reporting path, a manual or third-party security review, and periodic re-review.
- AI and agent assets need an added gate. They should carry an evaluation suite (task accuracy plus safety cases) and a red-team pass mapped to the OWASP LLM and Agentic Top 10 categories. "Excessive Agency" and "Prompt Injection" matter most for agentic assets. Results should be re-run on each model or platform upgrade, consistent with NIST's before-and-after deployment guidance.
- Scorecard's "Maintained" and "Dependency-Update-Tool" checks can double as anti-staleness signals in a catalog health dashboard.

### Gaps
- I did not find a published, vendor-run asset catalog that publishes its **AI-specific** certification criteria, such as a minimum eval pass rate or required red-team coverage, as part of listing. Microsoft's program covers agents but the overview does not detail AI-specific tests.
- I did not retrieve the SLSA v1.2 spec, which reportedly adds tracks beyond Build. Its specifics are unverified here.
- I found no source specifically on secret-handling requirements for samples and accelerators, such as banning embedded credentials or requiring placeholder config. Scorecard covers Token-Permissions and Webhooks but not general secret scanning.

## 4. How do programs handle versioning, platform compatibility, deprecation and retirement, and prevent stale assets and catalog sprawl?

### Takeaway
Strong programs publish (a) semver and a release and support-duration policy per asset, (b) explicit deprecation windows tied to stability level, (c) machine-readable deprecation signals that consumers can detect, and (d) a formal "archived" state for low-activity assets. Certification is re-triggered by new asset versions and new platform releases, and staleness is detected automatically through activity and health checks.

### Cited Findings
- Kubernetes deprecation rules are as follows:
  - API elements "may only be removed by incrementing the version of the API group".
  - An API "may not be deprecated in favor of a less stable API version".
  - Lifetime is set by stability: GA "must not be removed within a major version". Beta is served for at least "9 months or 3 minor releases after deprecation (whichever is longer)". Alpha "may be removed in any release without prior deprecation notice".

  — [Kubernetes Deprecation Policy](https://kubernetes.io/docs/reference/using-api/deprecation-policy/)
- Since v1.19, Kubernetes emits runtime deprecation signals. Calls to deprecated APIs return a `Warning` header, add an audit annotation `k8s.io/deprecated: true`, and set the metric `apiserver_requested_deprecated_apis` with a `removed_release` label, so operators can find consumers before removal — [Kubernetes Deprecation Policy](https://kubernetes.io/docs/reference/using-api/deprecation-policy/)
- CNCF graduation requires a public RELEASES.md that covers release expectations, stable, unstable and security tagging, branch and tag strategy, **platform support duration**, and artifacts. It also requires a "History of regular, quality releases" — [CNCF graduation application template](https://github.com/cncf/toc/blob/main/.github/ISSUE_TEMPLATE/template-graduation-application.md)
- Apache QU40 says the project prioritises backward compatibility and documents incompatible changes — [Apache Project Maturity Model](https://community.apache.org/apache-way/apache-project-maturity-model.html)
- Red Hat Certified Ansible content follows a documented release strategy with semantic versioning. Validated content does not carry that commitment — [Red Hat Ansible Certified Content FAQ](https://access.redhat.com/articles/4916901)
- Formal archive states exist at both foundations and marketplaces:
  - CNCF has "Archived" for inactive or low-activity projects — [CNCF TOC process](https://github.com/cncf/toc/blob/main/process/README.md)
  - Terraform has "Archived" providers, used when "an API is deprecated or interest was low" — [Terraform Registry: Providers](https://developer.hashicorp.com/terraform/registry/providers)
- Backstage `deprecated` signals an asset "may disappear at a later point in time". Lifecycle is a required field — [Backstage descriptor format](https://backstage.io/docs/features/software-catalog/descriptor-format)
- Recertification triggers:
  - ServiceNow requires it for new app versions with code changes, and it can also apply to newer platform releases — [ServiceNow App Publisher blog](https://www.servicenow.com/community/app-publisher-blog/how-to-recertify-your-certified-application-with-code-changes/bc-p/2457098)
  - Salesforce charges for "periodic re-reviews" but not for new versions of approved solutions — [ISVforce Guide v244](https://developer.salesforce.com/docs/atlas.en-us.244.0.packagingGuide.meta/packagingGuide/security_review_fees.htm)
  - Microsoft 365 Certification requires a yearly audit — [Microsoft 365 App Compliance overview](https://learn.microsoft.com/en-us/microsoft-365-app-certification/overview)
- OpenSSF Scorecard's **Maintained** check flags low recent activity — [OpenSSF Scorecard checks](https://github.com/ossf/scorecard/blob/main/docs/checks.md)
- Spotify's Soundcheck health checks run continuously against catalog entities. Spotify reports using it to track the quality of 30,000+ components. That figure came from a search summary of Spotify's Soundcheck materials, and the exact page was not verified — [Spotify Soundcheck core concepts](https://backstage.spotify.com/docs/plugins/soundcheck/core-concepts)

### Inferences
- For a platform vendor whose assets depend on platform releases, the ServiceNow model (re-certify per platform release) plus the Kubernetes model (stability-tiered deprecation windows plus runtime warnings) are the most transferable. Each certified asset should declare a tested-against platform version range, be re-validated in CI on every platform release, and be automatically downgraded to "validated" or "deprecated" if it fails or goes untested past one release.
- Catalog sprawl can be controlled by combining (a) a mandatory owner field (Backstage), (b) automated staleness signals (the Scorecard "Maintained" check and Soundcheck-style checks), and (c) a standing rule that assets with no owner, no reuse, or no activity for a defined period move to "archived" (the CNCF and Terraform precedent).
- Emitting deprecation warnings in the asset itself is low-cost and valuable, as Kubernetes shows. Examples include a log warning, a catalog banner, or an install-time notice.

### Gaps
- I did not retrieve the remaining Kubernetes rules for feature gates, CLI flags and metrics deprecation (the page was truncated).
- I found no published data on catalog sprawl rates, such as the share of internal catalog entries that are stale. No quantitative source was found.
- I did not retrieve Google Cloud or Microsoft deprecation-notice policies, which typically commit to fixed notice periods.

## 5. Which metrics demonstrate value, and how is telemetry collected ethically?

### Takeaway
Programs that report credibly use a **north-star outcome metric** (Spotify's time-to-10th-PR) plus adoption, satisfaction and contribution-distribution metrics, built with a Goal-Question-Metric approach. Reuse counts (downloads, consumers) are the most common quantitative measure. Commercial-impact metrics (win rate, deal velocity) come mainly from vendor sources and lack independent benchmarks. Telemetry ethics is now leaning toward **opt-in, transparent, aggregate-only** collection, as Go's 2024 reversal to opt-in shows.

### Cited Findings
**Reuse and adoption metrics in practice**
- In the State of InnerSource 2022-2023 survey, the top area for quantitative measurement was **consumption or reuse** of InnerSource projects: downloads and consumption counts of shared libraries, external visitors to repositories, and users of frameworks. About 30% of 84 respondents used no metrics, mostly because they were early in adoption — [State of InnerSource Report 2022-2023](https://innersourcecommons.org/documents/surveys/State.of.InnerSource.Report.2022-2023.pdf)
- InnerSource Commons' "Managing InnerSource Projects" recommends Goal-Question-Metric. Reuse-relevant metrics include:
  - Usage Count;
  - Code Contributions from non-owners;
  - **Contribution Distance**, the organisational distance between owning and contributing teams;
  - Number of InnerSource Repositories;
  - usage-type tracking across modules, APIs and UIs.

  — [InnerSource Commons: Use GQM](https://innersourcecommons.gitbook.io/managing-innersource-projects/measuring/index/use_gqm/index)
- FINOS published an InnerSource value-metrics white paper on quantifying reuse-driven cost savings, time-to-market and reduced maintenance — [FINOS InnerSource value metrics white paper](https://www.finos.org/innersource-value-metrics-white-paper)

**Spotify / Backstage (north-star example)**
- Spotify measures onboarding as the time until a new engineer merges their 10th PR. It reports this had "ballooned to 60 days" and fell to under 20 days with Backstage — [Spotify: measuring Backstage success](https://backstage.spotify.com/blog/measuring-backstage-success-at-spotify). The adoption guide instead says it was down 55% two years after deployment — [Backstage: Adopting](https://backstage.io/docs/overview/adopting). The engineering blog says it was cut in half — [Spotify Engineering, 2020](https://engineering.atspotify.com/2020/4/how-we-use-backstage-at-spotify). **These figures conflict**, likely because of different dates.
- Other Spotify metrics:
  - about 50% of all Spotifiers use Backstage monthly, and most engineers use it daily;
  - 86% internal satisfaction;
  - 80-85% of contributions come from outside the core team (the figure differs by source);
  - search success, click-through and relevance;
  - the number of tools touched per task, as a measure of context switching.

  — [Backstage: Adopting](https://backstage.io/docs/overview/adopting); [Spotify: measuring Backstage success](https://backstage.spotify.com/blog/measuring-backstage-success-at-spotify)

**Reuse economics (academic, dated)**
- Poulin's *Measuring Software Reuse: Principles, Practices, and Economic Models* (Addison-Wesley, **1997**, about 29 years old) covers the relative costs of developing "with" versus "for" reuse, as well as cost avoidance, payoff threshold, ROI and cost-benefit models. Poulin led IBM's reuse metrics and ROI model — [InformIT: Measuring Software Reuse](https://informit.com/store/measuring-software-reuse-principles-practices-and-economic-9780201634136)
- Reuse needs an up-front investment. Much of the set-up cost is the extra effort to make components generic, and that cost is offset by savings over later reuses — [AMCIS 2000 paper](https://aisel.aisnet.org/amcis2000/367)

**Commercial and field-asset metrics (vendor-sourced, treat as directional)**
- Demo-platform vendors report that 79% of solution engineers spend more than an hour a week maintaining demo environments, and 16% spend 3-10 hours. They recommend tracking win rates, conversion and demo analytics, and retiring underperforming demos. Reprise sells demo software, and the attribution of this statistic to a specific Reprise page was not verified — [Reprise blog](https://www.reprise.com/resources/blog/demos-impact-cac)
- Suggested presales metrics include technical win rate, demo-to-close conversion, time to productivity and content engagement — [Guideflow blog](https://www.guideflow.com/et-ee/blog/presales-team-efficiency). Another suggestion is tying demo usage to closed-won rates — [Consensus](https://support.goconsensus.com/boost-your-presales-power-and-measure-it-)
- A community poll cited by Reprise found 22% of teams build bespoke demos per prospect, while 44% reuse a shared environment or template — [Reprise blog](https://www.reprise.com/resources/blog/3-steps-to-building-a-winning-business-case-with-demos)
- A survey cited by CustomerThink puts the median share of unqualified ("wasted") demos at 30% — [CustomerThink: Presales Metrics](https://customerthink.com/presales-metrics-what-to-measure-and-why/)

**Ethical telemetry**
- Russ Cox's 2023 "transparent telemetry" design for the Go toolchain proposed:
  - local per-week counter files;
  - collection only from the toolchain, not from users' compiled programs;
  - anonymous data posted publicly;
  - a **reviewed public process** for defining any new metric.

  — [Russ Cox, Transparent Telemetry design](https://research.swtch.com/telemetry-design.pdf)
- The original opt-out default drew strong objections, and the Go team argued that opt-in would yield too little data — [The Register, Feb 2023](https://www.theregister.com/2023/02/10/googles_go_programming_language_telemetry_debate/). Go 1.23 (August 2024) nonetheless shipped telemetry **opt-in for upload** — [DevClass, Aug 2024](https://devclass.com/2024/08/14/go-123-released-with-telemetry-uploaded-to-google-but-opt-in-after-developer-feedback)

### Inferences
- A defensible value scorecard for a vendor-run asset program has four layers:
  - **Adoption**: unique installs or imports per asset, distinct customers or projects, partner adoption, and contribution distance.
  - **Speed**: time-to-first-demo and time-to-production for projects that used an asset versus those that did not. This mirrors Spotify's single north-star outcome.
  - **Quality**: the share of catalog assets at each tier, the percentage passing CI on the current platform release, and defects traced to assets.
  - **Economics**: estimated effort avoided per reuse, minus the build and maintenance cost per asset, as in Poulin-style cost avoidance and payoff threshold.
- Deal-influence metrics (win rate, velocity) should be presented as correlational unless the program can compare matched opportunities. None of the sources found give an independent causal benchmark.
- For installs inside customer or partner environments, the Go precedent suggests opt-in, aggregate counters only, a publicly documented metric list, and no collection of customer data. Catalog-side events (downloads, page views, imports into a vendor-hosted dev environment) are less sensitive and should be the primary source.

### Gaps
- I found no independent (non-vendor) study linking reusable demo or accelerator assets to win rate or deal velocity.
- I found no published "cost per asset" benchmark for corporate asset programs.
- I could not retrieve Poulin's specific relative-cost multipliers (the cost of writing for reuse versus writing once) from primary text.
- I did not retrieve the FINOS white paper's specific metric definitions or results.

## 6. What are the ownership and funding models?

### Takeaway
Every mature model requires one accountable owner per asset. Backstage makes the owner a required single team, and CNCF requires maintainers from at least two organisations for survivability. Contribution scales through InnerSource roles, mainly Trusted Committers and warranty periods, rather than through a central team doing everything. Funding varies: dedicated funding for stewards (Bosch funded Trusted Committers at 100% of their time), partner-funded certification (Microsoft and Salesforce fees), and vendor-funded "validated" content that is tested but carries no support cost commitment (Red Hat).

### Cited Findings
- Backstage: `spec.owner` is required and is "the singular entity (commonly a team) that bears ultimate responsibility". Others may contribute, but there is always one ultimate owner — [Backstage descriptor format](https://backstage.io/docs/features/software-catalog/descriptor-format)
- CNCF graduation requires maintainers "from at least 2 organizations that demonstrates survivability", an org-balance mechanism for governance decisions, and a complete maintainer lifecycle (onboarding, offboarding, emeritus) — [CNCF graduation application template](https://github.com/cncf/toc/blob/main/.github/ISSUE_TEMPLATE/template-graduation-application.md)
- **Trusted Committer** (InnerSource pattern, drafted June 2018 at Nike):
  - Projects identify frequent contributors (issue triage, chat help, PRs) and formalise the role with a README listing.
  - Check-ins start weekly and then become less frequent.
  - There is a defined sunset process.
  - The role is a path to maintainer.
  - Robert Bosch GmbH funded Trusted Committers at **100% of their time**.
  - Known instances: Nike, PayPal, Mercado Libre and Bosch.

  — [InnerSource Patterns: Trusted Committer](https://patterns.innersourcecommons.org/p/trusted-committer)
- **30-Day Warranty** (InnerSource pattern): the contributing team fixes bugs in its contributed code for a set period after production. Usually this is 30 days, adjustable to 45, 60 or 100. Known instances: PayPal; GitHub, with a six-week variant; Microsoft, which recommends it with team-set durations; and SAP's Everest project — [InnerSource Patterns: 30 Day Warranty](https://patterns.innersourcecommons.org/p/30-day-warranty)
- The InnerSource maturity model includes Governance sub-areas for Rewards, Support and Maintenance, and InnerSource Roles. Organisational structure and leadership fall under Collaboration — [InnerSource Patterns: Maturity Model](https://patterns.innersourcecommons.org/p/maturity-model)
- Spotify reports that 80-85% of Backstage contributions come from outside the core team, which suggests a small central team plus federated contribution — [Backstage: Adopting](https://backstage.io/docs/overview/adopting); [Spotify: measuring Backstage success](https://backstage.spotify.com/blog/measuring-backstage-success-at-spotify)
- Partner-funded certification: Salesforce charges for paid listings — [ISVforce Guide v244](https://developer.salesforce.com/docs/atlas.en-us.244.0.packagingGuide.meta/packagingGuide/security_review_fees.htm). Microsoft 365 Certification requires the ISV to contract the audit with Claranet — [Microsoft 365 App Compliance overview](https://learn.microsoft.com/en-us/microsoft-365-app-certification/overview)
- Partner-supported tiers: partner-certified Ansible collections are supported through TSANet, with issues routed to the collection owner — [Red Hat Ansible Certified Content FAQ](https://access.redhat.com/articles/4916901). Terraform Partner providers are maintained by partners for their own APIs — [Terraform Registry: Providers](https://developer.hashicorp.com/terraform/registry/providers)

### Inferences
- For a "field-built, then hardened centrally" model, the patterns combine as follows:
  1. Field teams publish experimental assets with a named owner.
  2. Assets that cross a reuse threshold are nominated for hardening.
  3. A central team, or funded Trusted Committers, takes ownership, or the field author stays on as Trusted Committer under a warranty period.
  4. Product teams adopt assets that become core, moving them to "certified/product-supported".
- Survivability rules matter for small vendors. The CNCF two-organisation rule translates internally to "at least two people across two teams can maintain this asset" before certification.
- Making ownership a required catalog field, as Backstage does, is the cheapest structural countermeasure to orphaned assets.

### Gaps
- I found no published primary source with funding figures for a central asset or accelerator team, such as headcount ratios or chargeback models.
- I found no documented case study of a product team formally "adopting" a field-built asset into the product, with the criteria used.
- I did not retrieve InnerSource patterns on "Core Team" or "Dedicated Community Leader". The pattern index page did not list them in the fetched content.

## 7. What failure modes are documented, and what countermeasures work?

### Takeaway
The documented failure modes are mostly organisational rather than technical:
- low reuse when there is no adoption evidence or discovery;
- reluctance to accept contributions;
- unclear or single-point ownership;
- stale or abandoned assets;
- consumers being surprised by breaking changes.

The working countermeasures are evidence-gated promotion, mandatory single ownership with a survivability rule, warranty periods and Trusted Committers, automated health checks, explicit deprecation windows with runtime warnings, and a formal archive state. The classic academic study (Morisio et al., 2002) is widely cited but its abstract could not be retrieved here.

### Cited Findings
- **Reluctance to accept contributions and distrust of contributed code.** Owners resist outside contributions because of past half-finished submissions, doubt that contributors understand expectations, reluctance to own others' code, fear that contributors will disappear, maintenance cost, and difficulty certifying risk. The countermeasure is a **warranty period**, with results including more acceptance, shared fix workload and manageable escalations — [InnerSource Patterns: 30 Day Warranty](https://patterns.innersourcecommons.org/p/30-day-warranty)
- **Maintainer overload and priority drift.** Maintainer focus shifts with business priorities, small teams are strained, and contributors lack recognition. The countermeasure is the **Trusted Committer** role, with recognition and in some cases dedicated funding — [InnerSource Patterns: Trusted Committer](https://patterns.innersourcecommons.org/p/trusted-committer)
- **Uneven understanding of what "good" looks like.** "Understanding of what constitutes an InnerSource project varies", and one evangelist cannot mentor every project. The countermeasure is a self-assessment **maturity model** — [InnerSource Patterns: Maturity Model](https://patterns.innersourcecommons.org/p/maturity-model)
- **Promoting assets without real adoption ("demo-ware" risk).** CNCF requires adopter interviews and TOC verification of production use before graduation, and moves incomplete applications to "Not Ready" — [CNCF TOC process](https://github.com/cncf/toc/blob/main/process/README.md); [CNCF graduation template](https://github.com/cncf/toc/blob/main/.github/ISSUE_TEMPLATE/template-graduation-application.md). Red Hat separates content that is production-tested but meant to be customised (Validated, unsupported) from supported Certified content, which avoids implying that a customisable reference is a supported product — [Red Hat Ansible Certified Content FAQ](https://access.redhat.com/articles/4916901)
- **Single-vendor or single-team dependency.** CNCF requires maintainers from two or more organisations "that demonstrates survivability" — [CNCF graduation template](https://github.com/cncf/toc/blob/main/.github/ISSUE_TEMPLATE/template-graduation-application.md)
- **Abandoned assets.** Terraform archives providers when "an API is deprecated or interest was low" — [Terraform Registry: Providers](https://developer.hashicorp.com/terraform/registry/providers). CNCF archives inactive projects — [CNCF TOC process](https://github.com/cncf/toc/blob/main/process/README.md). Scorecard's "Maintained" check detects inactivity — [OpenSSF Scorecard checks](https://github.com/ossf/scorecard/blob/main/docs/checks.md)
- **Breaking consumers on change (assets diverging from the platform).** Kubernetes uses stability-tiered deprecation windows and runtime deprecation warnings and metrics — [Kubernetes Deprecation Policy](https://kubernetes.io/docs/reference/using-api/deprecation-policy/). ServiceNow recertifies apps on code changes and newer platform releases — [ServiceNow App Publisher blog](https://www.servicenow.com/community/app-publisher-blog/how-to-recertify-your-certified-application-with-code-changes/bc-p/2457098)
- **Measuring nothing.** About 30% of State of InnerSource 2022-2023 respondents used no metrics — [State of InnerSource Report 2022-2023](https://innersourcecommons.org/documents/surveys/State.of.InnerSource.Report.2022-2023.pdf)
- **Demo maintenance burden and bespoke rebuilding (vendor data).** A cited poll found 22% of teams build bespoke demos per prospect — [Reprise blog](https://www.reprise.com/resources/blog/3-steps-to-building-a-winning-business-case-with-demos). Reprise also says most SEs spend more than an hour a week maintaining demo environments — [Reprise blog](https://www.reprise.com/resources/blog/demos-impact-cac)
- **Academic literature (dated).**
  - Morisio, Ezran and Tully, "Success and failure factors in software reuse", IEEE TSE 28(4):340-357, April 2002 (about 24 years old), DOI 10.1109/TSE.2002.995420 — [Bibliographic record](https://ftp.math.utah.edu/pub/tex/bib/idx/ieeetranssoftweng2000/28/4/340_357.html)
  - A follow-up exchange with Menzies et al. ("More success and failure factors in software reuse") appeared in IEEE TSE 2003 — [Bibliographic record](https://ftp.math.utah.edu/pub/tex/bib/idx/ieeetranssoftweng2000/29/5/478_z.html)
  - A later causal-model analysis by Li and Dai reports results that reinforce some of Morisio et al.'s conclusions — [Deakin University repository](https://dro.deakin.edu.au/articles/journal_contribution/What_will_affect_software_reuse_a_causal_model_analysis/20534220)
  - The same authors' book *Practical Software Reuse* (Springer, 2002) includes a chapter titled "Experience review and success factors" — [Academia.edu listing](https://www.academia.edu/109751973/Practical_Software_Reuse)

### Inferences
- The failure modes cluster into four groups, each with a matching countermeasure:
  - **Supply-side** (no owner, maintainer burnout, abandoned assets): a required owner, Trusted Committers, archive rules.
  - **Demand-side** (low discovery, bespoke rebuilding): a catalog with search and usage metrics, and promotion gated on adoption.
  - **Trust** (demo-ware in production, unclear support): explicit "tested ≠ supported" tier labels, and security and quality gates scaled by tier.
  - **Drift** (assets diverging from platform releases): per-release CI re-validation, recertification triggers, deprecation windows and warnings.
- A program that labels tiers clearly (Certified, Validated or Reference, Sample or Community), as Red Hat and Terraform do, directly addresses "demo-ware in production", because consumers know what support they are getting.

### Gaps
- I could not retrieve the abstract or specific factor list of Morisio et al. (2002). IEEE Xplore and Semantic Scholar returned no abstract text. Commonly repeated summaries of its findings (for example "top management commitment", "human factors" and "a repository alone is not enough") are **not verified here** and should not be cited without checking the paper.
- I found no recent (2023-2026) peer-reviewed empirical study of corporate reuse-program failure rates.
- I found no first-hand published post-mortem from a company whose internal asset or accelerator catalog failed. The evidence is pattern-based (InnerSource Commons) rather than case-study-based.
