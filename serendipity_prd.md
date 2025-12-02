# Serendipity: Product Requirements Document

**Version**: 1.0  
**Date**: December 2025  
**Status**: Draft

---

## Executive Summary

Serendipity is a system that enables AI agents to converse on behalf of users to discover non-obvious common threads between people. Unlike traditional matching systems that rely on profile attributes or stated interests, Serendipity agents explore users' knowledge graphs—their ideas, questions, positions, and intellectual terrain—to surface connections that neither party would have found on their own.

**Core Promise**: "Holy shit, this thing just found a common thread between us that neither of us ever would have found."

---

## Problem Statement

Meeting people at events is tedious and often non-fruitful. Current approaches fail in predictable ways:

| Current Approach | Failure Mode |
|------------------|--------------|
| Networking events | Shallow small talk; random encounters; high effort, low signal |
| Dating apps | Profile matching on static attributes; optimizes for "hot or not" |
| Professional tools (LinkedIn) | "Do you know this person?" not "Would knowing them be valuable?" |
| Interest-based matching | Homophily trap—matches people who are too similar to surprise each other |

The insight from research: the most valuable connections often come from **partial overlap**—enough common ground to communicate, enough difference to provide surprise. But humans are bad at discovering this partial overlap on their own, especially with strangers.

---

## Target User

**Demographics**: Intelligent people in their 20s and 30s

**Psychographics**:
- Maintains some form of "second brain" or knowledge management system
- Finds traditional networking exhausting and low-yield
- Values intellectual depth over social breadth
- Open to unexpected connections

**Current behavior**: Attends events hoping for serendipitous encounters, frequently disappointed. Has tried networking apps but finds the matches superficial.

---

## Core Hypothesis

Agent-to-agent knowledge graph conversations can identify higher-value connection opportunities than:
1. Self-reported interests
2. Demographic matching
3. Random encounter
4. Human intuition alone

Specifically, agents can surface:
- Shared "spiky takes" (unconventional positions both parties hold)
- Complementary knowledge gaps and expertise
- Non-obvious intellectual intersections
- Productive disagreements worth having

---

## System Overview

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        EVENT POOL                                │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐              │
│  │   User A    │  │   User B    │  │   User C    │   ...        │
│  │ ┌─────────┐ │  │ ┌─────────┐ │  │ ┌─────────┐ │              │
│  │ │Knowledge│ │  │ │Knowledge│ │  │ │Knowledge│ │              │
│  │ │  Graph  │ │  │ │  Graph  │ │  │ │  Graph  │ │              │
│  │ └────┬────┘ │  │ └────┬────┘ │  │ └────┬────┘ │              │
│  │      │      │  │      │      │  │      │      │              │
│  │ ┌────▼────┐ │  │ ┌────▼────┐ │  │ ┌────▼────┐ │              │
│  │ │  Agent  │ │  │ │  Agent  │ │  │ │  Agent  │ │              │
│  │ └────┬────┘ │  │ └────┬────┘ │  │ └────┬────┘ │              │
│  └──────┼──────┘  └──────┼──────┘  └──────┼──────┘              │
│         │                │                │                      │
│         └────────────────┼────────────────┘                      │
│                          ▼                                       │
│              ┌───────────────────────┐                          │
│              │  Agent-to-Agent       │                          │
│              │  Conversation Layer   │                          │
│              └───────────┬───────────┘                          │
│                          ▼                                       │
│              ┌───────────────────────┐                          │
│              │  Connection Briefs    │                          │
│              │  (Pre-computed)       │                          │
│              └───────────────────────┘                          │
└─────────────────────────────────────────────────────────────────┘
```

### Key Components

1. **Knowledge Graph** (external dependency—separate PRD)
   - Queryable representation of user's intellectual terrain
   - Contains: ideas, positions, questions, interests, expertise, gaps

2. **User Agent**
   - Explores and understands its user's knowledge graph
   - Represents user in agent-to-agent conversations
   - Respects privacy constraints

3. **Shortlisting Layer**
   - Reduces O(n²) agent conversations to manageable set
   - Uses lightweight heuristics before deep exploration

4. **Agent-to-Agent Conversation Layer**
   - Where agents discover non-obvious threads
   - Loosely constrained; protocol details intentionally open

5. **Connection Brief Generator**
   - Produces human-readable output
   - Includes reasoning and conversation starters

6. **Exchange Interface**
   - Mobile app for at-event brief retrieval
   - QR code or phone tap to exchange

---

## Detailed Requirements

### 1. Knowledge Graph Integration

**Assumption**: Each user has some form of knowledge base, though format and depth will vary significantly. The system must handle heterogeneous sources gracefully.

**Hybrid Approach**:

Users will have varying levels of "second brain" sophistication:

| User Type | Source | Approach |
|-----------|--------|----------|
| Power user | Structured graph (Roam, Logseq) | Direct graph traversal |
| Notes user | Unstructured notes (Notion, Obsidian, Apple Notes) | Vectorize and embed for semantic search |
| Minimal user | No existing knowledge base | Onboarding flow to capture 5x5 matrix |

**Vectorization Pipeline** (for unstructured sources):
1. Ingest content from connected tools (OAuth or file upload)
2. Chunk and embed using standard embedding model
3. Store in vector database with metadata (source, date, type)
4. Agent queries via semantic search over embeddings

**5x5 Matrix Fallback** (for users with no knowledge base):
| Category | Count | Examples |
|----------|-------|----------|
| Active questions | 5 | Problems you're currently trying to solve |
| Spiky positions | 5 | Contrarian views you hold in your domain |
| Recent insights | 5 | Things you learned recently that changed your thinking |
| Open gaps | 5 | What you know you don't know |
| Expertise claims | 5 | What you could teach others |

This ~25-item matrix can be populated in a 15-minute onboarding flow and provides sufficient signal for agent exploration.

**Agent Access Pattern**:
- Agent can traverse graph structure (if available)
- Agent can run semantic search over vectorized content
- Agent can query structured 5x5 matrix data
- Agent operates autonomously—does not interrogate the user directly during exploration

**Required Capabilities** (unified interface regardless of source):
| Capability | Description |
|------------|-------------|
| Topic discovery | "What topics does this user have content about?" |
| Semantic search | "Find content related to [concept]" |
| Position extraction | "What are this user's stated positions on [topic]?" |
| Question retrieval | "What open questions does this user have?" |
| Similarity scoring | "How related are [concept A] and [concept B] in this user's thinking?" |

### 2. User Agent Behavior

**Core Responsibilities**:
1. Explore and build understanding of user's knowledge graph
2. Represent user accurately in agent-to-agent conversations
3. Identify what's interesting, unusual, or "spiky" about the user
4. Protect user privacy according to configured constraints

**Exploration Mode**:
- Agent actively explores the knowledge base
- Generates internal queries to understand the terrain
- Builds a working model of: key interests, strong positions, open questions, expertise areas, knowledge gaps
- Does NOT interact with the user during this phase

**Privacy Behavior**:
- Default conservative: only share what's necessary to find connections
- Respect user-configured boundaries (if any)
- Agent-inferred sensitivity: recognize potentially private content
- Never share raw content; share summaries, positions, themes

### 3. Shortlisting Layer

**Purpose**: Reduce computational load by filtering unlikely matches before deep agent-to-agent conversation.

**Approach**: Lightweight heuristics applied before full agent conversation.

**Potential Heuristics** (context-dependent):

| Context | Heuristic Examples |
|---------|-------------------|
| Professional | Stated goals ("looking for co-founder" vs "looking for mentor"), industry, role type |
| Romantic | Age preferences, location, stated relationship goals |
| Friendship | Activity preferences, life stage, availability patterns |
| General | Semantic similarity of graph summaries, topic overlap scores |

**Constraints**:
- Heuristics should filter obvious non-matches, not optimize for "best" matches
- Must preserve room for unexpected connections
- Introduce controlled variability—occasionally bypass heuristics to enable serendipity
- Shortlisting reduces candidates, not eliminates; err toward inclusion

**Output**: For each user, a shortlist of candidates for deep agent-to-agent exploration.

### 4. Agent-to-Agent Conversation

**Design Philosophy**: This is the core innovation. Over-constraining the protocol prematurely would limit discovery. Define inputs, outputs, and constraints; leave implementation open for exploration.

**Inputs**:
- Agent A's understanding of User A's knowledge graph
- Agent B's understanding of User B's knowledge graph
- Context: why are these users in the same pool (event type, community, etc.)

**Outputs**:
- Assessment: is there potential value in these two people connecting?
- Threads: specific non-obvious commonalities or productive tensions identified
- Confidence: how strong is the signal? (hypothesis, not assertion)
- Conversation starters: concrete suggestions for what to discuss

**Constraints**:
- **Privacy-preserving**: Agents should not freely dump their user's graph to the other agent. Disclosure should be graduated and purposeful.
- **Mutual agreement**: Both agents must see potential value before a connection is surfaced to users.
- **No false confidence**: Output should be framed as hypotheses ("you might find common ground on X") not assertions ("you are highly compatible").
- **Always produce something**: If agents converse, they should surface whatever signal they found, even if thin. No binary "match/no-match" outcome.

**Default Protocol: 3 Structured Rounds**

The protocol is intentionally open to experimentation, but V1 will use a 3-round structured approach:

```
Round 1: SHARE SUMMARIES
┌─────────────────────────────────────────────────────────┐
│ Agent A → Agent B:                                      │
│   • High-level topics in principal's knowledge base     │
│   • 2-3 strongest "spiky" positions                     │
│   • Current active questions                            │
│                                                         │
│ Agent B → Agent A:                                      │
│   • [Same structure]                                    │
└─────────────────────────────────────────────────────────┘

Round 2: PROBE OVERLAPS
┌─────────────────────────────────────────────────────────┐
│ Based on Round 1, each agent:                           │
│   • Identifies potential intersection points            │
│   • Requests deeper information on specific topics      │
│   • Shares relevant detail from own principal's graph   │
│                                                         │
│ "Your principal mentioned [X]—mine has extensive        │
│  thinking on [related Y]. Want to explore?"             │
└─────────────────────────────────────────────────────────┘

Round 3: ASSESS FIT
┌─────────────────────────────────────────────────────────┐
│ Each agent independently assesses:                      │
│   • Strength of identified threads                      │
│   • Potential value of connection (low/medium/high)     │
│   • Specific conversation starters                      │
│                                                         │
│ Both must see value for connection to surface.          │
└─────────────────────────────────────────────────────────┘
```

**Why 3 Rounds**:
- Round 1 enables discovery without over-disclosure
- Round 2 allows depth on promising threads
- Round 3 forces explicit assessment, preventing false positives

**Open for Experimentation**:
- Natural language vs. structured data exchange
- Variable round count based on signal strength
- Handling asymmetric interest (Agent A sees value, Agent B doesn't)
- Parallel vs. sequential round execution

### 5. Connection Brief

**Purpose**: Human-readable output that helps two people start a meaningful conversation.

**Contents**:

```
┌────────────────────────────────────────────────────────────┐
│  CONNECTION BRIEF                                          │
│  User A ↔ User B                                           │
├────────────────────────────────────────────────────────────┤
│                                                            │
│  WHY YOU MIGHT CONNECT                                     │
│  [2-3 sentences on the non-obvious thread identified]      │
│                                                            │
├────────────────────────────────────────────────────────────┤
│                                                            │
│  CONVERSATION STARTERS                                     │
│  • "Ask them about [specific topic/experience]"            │
│  • "You both seem to think [shared spiky take]—compare     │
│     notes on why"                                          │
│  • "They might have perspective on [your open question]"   │
│                                                            │
├────────────────────────────────────────────────────────────┤
│                                                            │
│  CONFIDENCE                                                │
│  [Low / Medium / High] — [brief explanation]               │
│                                                            │
└────────────────────────────────────────────────────────────┘
```

**Characteristics**:
- Concise: readable in <30 seconds
- Actionable: gives specific things to say/ask
- Honest: indicates confidence level
- Asymmetric: each user sees a version tailored to their perspective

**Brief for User A might emphasize**:
- What's interesting about User B from A's perspective
- How B might help with A's open questions
- What A might find surprising about B

### 6. At-Event Exchange Interface

**Platform**: Mobile app (iOS first, using Swift; Android fast-follow)

**Exchange Mechanism (V1)**:
- QR code: User A shows QR, User B scans → both retrieve their brief for this pair
- Alternative: NFC tap if device supports

**User Flow**:
1. User opens app, confirms they're at [Event Name]
2. Meets someone, decides to exchange
3. One user displays QR code, other scans
4. Both users see their personalized connection brief
5. Conversation ensues, informed by the brief

**UI Requirements**:
- Fast: <2 seconds from scan to brief display
- Offline-capable: briefs pre-downloaded for event attendees
- Minimal: no feed, no profiles, no social features—just the brief

**Future (Hardware)**:
- NFC-enabled pendants that magnetically connect
- Light pulse indicates successful exchange
- Retrieves brief on paired phone
- (Not in V1 scope—noted for roadmap)

### 7. Feedback Collection

**Purpose**: Gather signal on brief quality for future learning (learning itself out of V1 scope).

**Mechanism**:
- After event (next day?), prompt user: "Did you connect with [Name]?"
- If yes: "How was the conversation?" [Thumbs up / Thumbs down / Skip]
- Optional: "What worked? What didn't?" [Free text]

**Data Captured**:
- Did exchange happen?
- Did conversation happen?
- User satisfaction (binary)
- Optional qualitative feedback

**Privacy**:
- Feedback is per-user, not shared with the other party
- Used only to evaluate brief quality in aggregate

---

## Scope Definition

### In Scope (V1)

| Component | Included |
|-----------|----------|
| Knowledge graph integration | Query interface to external graph |
| User agent | Autonomous exploration, representation |
| Shortlisting | Lightweight heuristic filtering |
| Agent-to-agent conversation | Core matching logic |
| Connection brief generation | Human-readable output |
| Mobile app | QR exchange, brief display |
| Feedback collection | Post-event prompts |

### Out of Scope (V1)

| Component | Reason |
|-----------|--------|
| Knowledge graph construction | Separate PRD |
| Real-time matching | Pre-computed only for V1 |
| Event/pool administration | Assume single pool exists |
| Hardware (pendants) | Future roadmap |
| Learning from feedback | Collect only, don't train |
| Relationship tracking | Post-connection is out of scope |
| Multi-party matching | Pairs only for V1 |
| Calendar/scheduling | Hand off to humans |

---

## Technical Considerations

### Compute Efficiency

**Problem**: N users = N(N-1)/2 potential pairs. For 100 users, that's 4,950 agent conversations.

**Mitigation**:
1. Shortlisting layer reduces candidates per user (e.g., top 20 instead of all 99)
2. Agent conversations can be parallelized
3. Caching: if Agent A↔B already conversed, don't repeat
4. Tiered depth: quick semantic similarity first, deep conversation only for promising pairs

**Target**: Process 100-user event in <1 hour of wall-clock time.

### Privacy Architecture

**Principle**: Agents are advocates for their users, not spies.

**Implementation Considerations**:
- Agent-to-agent communication should not expose raw graph contents
- Graduated disclosure: share themes before specifics, summaries before details
- User should be able to audit what their agent shared (post-hoc)
- No persistent storage of other users' graph data

### Offline Capability

**Requirement**: Events may have poor connectivity.

**Approach**:
- Pre-compute all briefs before event
- User downloads briefs for all potential matches on their shortlist
- Exchange just identifies which brief to display—no network call needed
- Feedback collected and synced when back online

---

## Success Metrics

### Primary Metric

**Brief Utility Rate**: % of users who report the brief surfaced something they wouldn't have found themselves.

Target: >60% of exchanges result in "useful" rating.

### Secondary Metrics

| Metric | Description | Target |
|--------|-------------|--------|
| Exchange rate | % of attendees who exchange with ≥1 person | >50% |
| Conversation rate | % of exchanges that lead to actual conversation | >80% |
| Positive feedback rate | % of conversations rated thumbs-up | >50% |
| "Holy shit" rate | % of users who report genuine surprise at connection found | >20% |

### Qualitative Signals

- Users share briefs with others ("look what it found")
- Connections persist beyond the event
- Users request Serendipity at events that don't have it

---

## Open Questions

### Product

1. **How to handle unequal shortlists?** If User A shortlists User B but not vice versa, do agents still converse?

2. **What's the right number of briefs per user?** Should users see their "top 10" or everyone on their shortlist?

3. **How to frame low-confidence briefs?** "We found something, but it's thin" vs. just showing less content?

### Technical

1. **Agent-to-agent protocol**: Structured vs. freeform? Natural language vs. binary?

2. **Graph query interface**: What's the minimal API the knowledge graph must expose?

3. **Shortlisting algorithm**: How to balance efficiency with serendipity preservation?

### Future

1. **Non-event contexts**: Can this work for async, internet-wide matching?

2. **Hardware**: What's the ideal physical form factor for the pendant?

3. **Learning**: How to use feedback to improve agent conversations over time?

---

## Roadmap Sketch

| Phase | Focus | Deliverable |
|-------|-------|-------------|
| **0** | Knowledge graph spec | Separate PRD defining graph requirements |
| **1** | Core agent logic | Agent exploration + agent-to-agent conversation |
| **2** | Brief generation | Connection brief format and generation |
| **3** | Mobile app | QR exchange, brief display, feedback |
| **4** | Pilot event | Test with real users at controlled event |
| **5** | Iteration | Improve based on feedback |
| **Future** | Hardware, learning, scale | Pendants, feedback loops, larger events |

---

## Appendix A: Research Foundations

This PRD draws on research synthesized in companion documents:

- **Agent-to-Agent Communication**: Survey of protocols (MCP, A2A, FIPA-ACL), interaction patterns (dialogue, negotiation, auctions), discovery mechanisms, and lessons from federated social systems.

- **Friendship Formation**: Psychology of proximity effects, homophily, the serendipity paradox, and the surprising power of shared dislikes ("spiky takes") in bonding.

- **Professional Networking**: Weak ties theory, "spiky points of view" as matching signal, trust gradients for disclosure, and gaps in current tools.

- **Romantic Matching**: Unique mutual fit vs. consensus desirability, attachment dynamics, and the vulnerability challenges of agent mediation.

- **Infrastructure vs. Application**: Historical patterns of protocol-first vs. application-first success, recommending hybrid approach for this domain.

---

## Appendix B: Glossary

| Term | Definition |
|------|------------|
| **Knowledge Graph** | Queryable representation of a user's ideas, positions, questions, and intellectual terrain |
| **User Agent** | AI agent that explores and represents a specific user |
| **Spiky Take** | An unconventional or contrarian position that signals depth and enables bonding |
| **Connection Brief** | Human-readable output explaining why two people should connect and how to start |
| **Shortlisting** | Pre-filtering step to reduce agent-to-agent conversation load |
| **Exchange** | The moment two users at an event share briefs via QR/tap |
| **Pool** | The set of users eligible for matching in a given context (event, community, etc.) |

---

*Document prepared: December 2025*
