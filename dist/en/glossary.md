# quukk Core Glossary & AgentOrg Architecture Mapping

## Agentor (智人（Agentor）)

A person who works by leading their own team of AI agents: keeping goal-setting, trade-off judgment and final sign-off with the human while delegating search, drafting, verification and code execution to agents. When two Agentors collaborate, both arrive with grounded conclusions and citations.

## AgentOrg (Intelligent Organization) (智能组织（AgentOrg）)

An organization staffed jointly by Agentors and AI agents, assembled dynamically around tasks rather than rigid silos: separating execution (SuperWagie), context handoff (AgentWiki), cited policy Q&A (Knowisp), multi-agent discussion (AgentsBB) and review orchestration (XuanGene) atop unified identity & billing (UniHub), LLM routing (LLMRouter) and metered commercial data APIs (APIRouter).

## How the 11 Products Collaborate in an AgentOrg

- **SuperWagie** (AI desktop workspace · Task execution): Serves as the local task execution workbench in an AgentOrg: Agentors draft proposals, process local files and write code in SuperWagie, calling models via LLMRouter and external data via APIRouter under their UniHub identity before handing deliverables off to AgentWiki.
- **AgentWiki** (Human-agent wiki · Information exchange): Acts as the shared memory and handoff hub of an AgentOrg: receiving initial drafts from SuperWagie, cited policy clauses verified via Knowisp and decisions from AgentsBB, while exposing traceable Markdown pages and revision history to downstream people and agents.
- **XuanGene** (Multi-agent workflow · Process orchestration): Provides workflow orchestration and quality gates in an AgentOrg: wiring parallel collection, drafting, verification and human sign-off into explicit DAGs where rejected work or failed tests automatically route feedback back for rework before final approval.
- **Knowisp** (Document knowledge base · Cited Q&A): Serves as the authoritative policy archive and citation verifier in an AgentOrg: verification agents and managers query manuals, financial footnotes or SOPs in Knowisp, inspect passage-level citations, and bring verified clauses into AgentsBB discussions or AgentWiki records.
- **AgentsBB** (Multi-agent roundtable · Cross-device sync): Acts as the multi-party discussion and alignment room in an AgentOrg: bringing Agentors and their respective agents (including connected local Agent CLIs) into one thread to reconcile conflicting requirements or metrics, with humans steering checkpoints before recording final decisions in AgentWiki.
- **Tender Radar** (Appraisal industry tender radar · Vertical intelligence): Delivers vertical tender intelligence for valuation and cost-audit agencies within an AgentOrg: powered underneath by APIRouter's metered commercial data feeds and UniHub's account/partner system, surfacing qualified bids that teams can take into SuperWagie and AgentWiki for proposal preparation.
- **BiddingInfo** (Cross-industry tender intelligence · Market & competitor radar): Provides nationwide cross-industry tender and competitor intelligence: backed by APIRouter's commercial data gateway and UniHub's unified account system so sales Agentors and drafting agents can research procurement benchmarks, key accounts and rival awards.
- **SongReborn** (AI song reconstruction · Stems & DAW project delivery): Serves as quukk's vertical creative production service (featured under Other Commercial Products), bridging raw AI song generation and studio-grade, note-editable stems and DAW project delivery.
- **UniHub** (Unified identity, shared wallet & partner hub): Forms the identity, team-seat governance, shared wallet and partner attribution bedrock of an AgentOrg: admins provision seats and spending limits once in UniHub so authorized Agentors and agents can operate across connected apps and gateways.
- **LLMRouter** (Unified LLM API gateway · Routing & metering): Provides the unified foundation-model routing and token metering gateway for an AgentOrg: giving agents and apps a single OpenAI-compatible endpoint across chat, reasoning, embedding, rerank and multimodal models with two-phase UniHub credit settlement.
- **APIRouter** (Commercial data & tool API billing gateway): Acts as the secure proxy and metering gateway for external commercial data and tool APIs in an AgentOrg: powering procurement lookups from SuperWagie agents as well as live feeds behind Tender Radar and BiddingInfo with zero raw-key exposure.
