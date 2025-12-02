# Infrastructure vs. Application: Strategic Tradeoffs in Building Agent-to-Agent Communication Systems

**A Research Analysis • December 2025**

---

## Executive Summary

The emergence of autonomous AI agents has created a critical strategic question: should organizations invest in building shared protocols for agent-to-agent communication, or focus on building specific applications that demonstrate immediate value? This analysis examines historical patterns, current market dynamics, and practical considerations to inform this decision.

### Key Findings

1. **Protocol-first approaches succeed when:** there is strong institutional backing, clear interoperability needs, and a critical mass of early adopters with aligned incentives (e.g., SMTP, HTTP, TCP/IP).

2. **Application-first approaches succeed when:** user value is immediately demonstrable, network effects can be captured by a single platform, and the problem space is still poorly defined (e.g., Facebook, Slack).

3. **Hybrid approaches often prevail:** successful applications frequently evolve into de facto standards or infrastructure, while successful protocols often need a "killer application" to drive adoption.

4. **For agent-to-agent communication specifically:** the current landscape suggests that multiple complementary protocols (MCP, A2A, ACP) will coexist, with application-layer frameworks (LangChain, AutoGen, CrewAI) driving practical adoption.

---

## Historical Patterns: Protocol-First vs. Application-First

### When "Protocol-First" Has Worked

Successful protocol-first approaches share several characteristics that enabled widespread adoption before any dominant application emerged.

#### SMTP/Email (1982-present)

SMTP represents perhaps the most successful protocol-first approach in computing history. When Jonathan Postel published RFC 821 in 1982, the internet was a small network of trusted academic and military institutions. The protocol's emphasis on reliability over security was appropriate for this environment and enabled rapid adoption.

**Success factors:**
- **Clear, bounded problem domain:** delivering text messages between machines
- **Strong institutional backing:** IETF standardization process
- **Low barrier to implementation:** "simple" protocol that could be implemented on limited hardware
- **Cooperative early community:** open relays that helped each other's mail reach its destination
- **Extensibility:** ESMTP (1995) added features without breaking backward compatibility

#### TCP/IP (1970s-1990s)

The "Protocol Wars" of the 1970s-1990s saw TCP/IP triumph over competing standards like OSI and X.25. TCP/IP's victory came not from technical superiority but from a combination of factors that made adoption easier.

**Success factors:**
- **Government mandate:** TCP/IP was made standard for U.S. military networks in 1982
- **Free reference implementations:** BSD Unix included TCP/IP at no additional cost
- **Technical simplicity:** "The technology is simple, efficient, is integrated into UNIX-type operating systems and costs nothing"
- **Commercial router ecosystem:** companies like Cisco emerged to support TCP/IP infrastructure

#### ActivityPub (2018-present)

ActivityPub became a W3C recommended standard in January 2018, but its adoption trajectory illustrates both the potential and limitations of protocol-first approaches in the modern era. The protocol gained significant traction only after external events (Twitter's 2022 acquisition by Elon Musk) drove users to seek alternatives.

**Mixed outcomes:**
- **Mastodon's dominance:** The largest implementation now effectively drives protocol evolution, sometimes creating frustration among other implementers
- **Big tech adoption:** Meta's Threads announced ActivityPub support, raising questions about protocol governance
- **Ongoing challenges:** Account portability, missing replies, and inconsistent implementations remain problems

---

### When "Application-First" Has Been Necessary

In many cases, successful infrastructure has emerged from applications rather than being designed as infrastructure from the start. This pattern is particularly common when the problem space is poorly defined or when network effects favor winner-take-all dynamics.

#### Facebook: Social Networking Site to Platform-as-Infrastructure

Facebook's evolution from a Harvard-only social network (2004) to a global platform-as-infrastructure represents one of the clearest examples of application-first success. Research characterizes this as a multi-stage evolution:

1. **Stage 1 (2006-2010):** Expansion with the launch of Facebook Development Platform, attracting third-party developers
2. **Stage 2:** The Graph API evolved from simple data access to complex layered governance
3. **Stage 3:** The User object transformed from a consumer profile to a "central gateway" with multiple roles (developer, business owner, advertiser)
4. **Stage 4:** Platform became "infrastructural power" influencing the entire digital advertising ecosystem

> *Key insight: Facebook didn't set out to build infrastructure—it built a compelling application and evolved infrastructure around user demand.*

#### Slack: Communication Tool to Work Operating System

Slack emerged accidentally from a failed video game project, with the internal communication tool proving more valuable than the game itself. Its evolution demonstrates how application success can drive platform ambitions.

**Evolution timeline:**
- **2014:** Public launch as messaging application
- **2015:** App Directory and API launched, transforming Slack into a platform with 150 initial apps
- **2016:** Slack Fund launched ($80M+ invested in ecosystem)
- **2021:** Acquisition by Salesforce ($27.7B) for enterprise integration
- **2025:** Positioning as "WorkOS"—the operating system for agentic work, with 2,500+ apps and 885,000 active developers

> *Key insight: "Slack's transition from product to platform was inevitable"—once user base reached critical mass, ecosystem value exceeded core product value.*

---

## What Each Path Requires

| Dimension | Framework/Protocol | Application |
|-----------|-------------------|-------------|
| **Primary Success Metric** | Adoption by other implementers; interoperability | User acquisition; engagement; revenue |
| **Governance Requirements** | Standards bodies; open processes; multi-stakeholder input | Internal product decisions; user feedback loops |
| **Time to Value** | Long (years to decades for broad adoption) | Short (immediate user value demonstration) |
| **Network Effects** | Cross-network (any compliant system can interoperate) | Same-network (value from users on same platform) |
| **Key Risk** | Failure to achieve critical mass; fragmentation | Platform lock-in; competitive displacement |
| **Required Investment** | Specification work; reference implementations; evangelism | UX design; user acquisition; go-to-market |

### Framework/Protocol Requirements in Detail

1. **Standards Body Involvement:** W3C, IETF, or industry consortium engagement requires sustained organizational commitment and willingness to accept external input on design decisions.

2. **Reference Implementations:** Multiple implementations prove interoperability and lower adoption barriers for newcomers.

3. **Backward Compatibility Discipline:** Breaking changes must be carefully managed; SMTP's core protocol has remained largely unchanged since 1982.

4. **Ecosystem Development:** Investment in documentation, developer relations, and community building over extended timeframes.

### Application Requirements in Detail

1. **Specific Value Proposition:** Clear articulation of what problem is solved for which users—the "minimum viable product" that tests core hypotheses.

2. **User Acquisition Strategy:** Understanding of the technology adoption lifecycle and specific tactics for crossing the "chasm" between early adopters and early majority.

3. **UX Excellence:** Products must be usable within "about 20 minutes"—users who can't get technology working will abandon it.

4. **Go-to-Market Execution:** Distribution channels, pricing strategy, and market positioning that align with target segment characteristics.

---

## The Agent-to-Agent Communication Landscape

### Emerging Protocol Standards

Multiple protocols have emerged to address different aspects of agent communication, suggesting a layered coexistence model rather than winner-take-all standardization.

#### Model Context Protocol (MCP) — Anthropic

Described as "the USB-C port for AI," MCP standardizes how LLM-based agents connect to data sources and tools. It provides a JSON-RPC client-server interface for secure tool invocation.

- **Focus:** Tool integration and context provision to LLMs
- **Adoption:** Growing rapidly; AWS joined the MCP steering committee
- **Position:** Execution layer—connects decision logic to tools

#### Agent-to-Agent Protocol (A2A) — Google

A2A addresses the coordination layer, enabling agents to share intents, delegate subtasks, and synchronize progress through peer-to-peer communication.

- **Focus:** Cross-platform agent collaboration and task delegation
- **Key feature:** "Agent Cards"—machine-readable JSON descriptors of agent capabilities
- **Adoption:** Launched 2025 with 100+ partners including Atlassian, Salesforce, SAP
- **Relationship to MCP:** Explicitly positioned as complementary: "A2A is an open protocol that complements Anthropic's MCP"

#### Agent Communication Protocol (ACP) — IBM/BeeAI

ACP is designed for local-first, real-time agent orchestration with minimal network overhead. It supports dynamic agent discovery and delegation within shared environments.

---

### Application-Layer Frameworks

While protocols define communication standards, frameworks provide the practical tools developers use to build agent systems. These frameworks are where most of the current adoption is happening.

#### LangChain/LangGraph

- **Adoption:** 80,000+ GitHub stars; "de facto standard for building LLM applications"
- **Enterprise traction:** "90% of respondents working in non-tech companies have or are planning to put agents in production"
- **Philosophy:** Modular orchestration with extensive tool integrations

#### AutoGen (Microsoft)

- **Approach:** Conversation-centric multi-agent framework where agents collaborate through dialogue
- **Strength:** Dynamic collaboration patterns; strong Microsoft ecosystem integration
- **Best for:** Research teams and experimental AI projects

#### CrewAI

- **Approach:** Role-based "crews" of specialized agents that mirror human team dynamics
- **Strength:** Rapid prototyping; intuitive mental model for team-oriented workflows
- **Example success:** E-commerce company achieved 75% reduction in catalog update time using role-based agent teams

---

### Does Agent-to-Agent Communication Require a Shared Standard?

The evidence suggests a nuanced answer:

1. **For intra-organization agents:** No shared standard is required. Organizations can use proprietary protocols or framework-specific approaches (LangChain, AutoGen, CrewAI) effectively.

2. **For cross-vendor agent collaboration:** Some standardization is necessary, but it may emerge from de facto dominance of a framework rather than formal standardization.

3. **For open agent ecosystems:** Formal protocols (A2A, MCP) become important, but adoption will likely be driven by successful applications demonstrating value.

The current landscape suggests that agents will likely communicate through multiple complementary protocols at different layers, with application frameworks abstracting complexity for developers. This mirrors how the web stack evolved: HTTP, HTML, CSS, and JavaScript serve different purposes but work together, with higher-level frameworks (React, Angular) simplifying development.

---

## Minimum Viable Approaches

The cheapest way to test core hypotheses differs significantly between infrastructure and application framings.

### Testing an Infrastructure Hypothesis

1. **Minimal specification:** Write a concise protocol spec (10-20 pages) addressing core use cases only.

2. **Reference implementation:** Build one working implementation demonstrating the protocol's viability.

3. **Partner implementation:** Get at least one other organization to implement independently—this tests whether the spec is implementable without your direct involvement.

4. **Interoperability demonstration:** Publicly demonstrate two independent implementations working together.

**Estimated effort:** 3-6 months with dedicated team; primary cost is coordination and specification iteration.

### Testing an Application Hypothesis

The MVP methodology emphasizes testing business hypotheses with minimal investment:

- **Value hypothesis:** Does the product deliver value to users once they try it?
- **Growth hypothesis:** How will new users discover and adopt the product?

**Practical approaches:**

- **Concierge MVP:** Manually perform the service the agent would provide to validate user demand (Airbnb founders personally photographed properties; Wealthfront began with human financial advisors).

- **Wizard of Oz MVP:** Simulate automation with human operators behind the scenes to test UX assumptions.

- **Landing page test:** Buffer's MVP was a two-page website testing whether people would sign up for the service—they achieved "validated learning" before writing any product code.

- **Video demo:** Dropbox created an explanatory video that generated 75,000 beta signups overnight, validating demand without building the full product.

**Estimated effort:** 2-8 weeks for initial validation; primary cost is user research and feedback iteration.

---

## Strategic Recommendations

Based on historical patterns and current market dynamics, the following strategic framework emerges:

### Build Protocol/Infrastructure When:

- The problem domain is well-understood and relatively stable
- Multiple parties have clear incentives to interoperate
- Strong institutional backing (standards body, major company consortium) is available
- The organization can commit to long-term maintenance and governance
- Winner-take-all dynamics are undesirable for your strategic position

### Build Application When:

- The problem space is still being defined
- Immediate user value is demonstrable
- Network effects can be captured within your platform
- Speed to market is competitively important
- You have resources for user acquisition and go-to-market execution

### Consider Hybrid Approach When:

- You're building an application but recognize future platform potential
- The market is fragmenting and a consolidating standard would benefit your position
- You have dominant market share and can effectively set de facto standards through your implementation choices

---

### For Agent-to-Agent Communication Specifically

The current moment suggests a hybrid approach is most practical:

1. **Start with application:** Build a compelling multi-agent application using existing frameworks (LangChain, AutoGen, CrewAI) to validate user value.

2. **Design for interoperability:** Architect with clean interfaces so future protocol adoption is feasible without rebuilding.

3. **Monitor protocol evolution:** Track MCP, A2A, and ACP developments; adopt as they mature and demonstrate interoperability benefits.

4. **Contribute to standards when beneficial:** If your application gains traction, contributing to relevant standards bodies can shape protocols toward your implementation patterns.

5. **Prepare for layered coexistence:** The most likely outcome is multiple protocols at different layers (like HTTP, TCP, and IP), not a single unified standard.

---

> *Final insight: The question is rarely "protocol or application" but rather "which comes first?" History shows that the most durable infrastructure often emerges from successful applications, while protocols designed in isolation frequently fail to achieve adoption. Build value first; infrastructure can follow.*
