# AD-044 — Unified Enterprise Innovation, Research & Experimentation Management Architecture

**Scope:** Group-Wide  
**Status:** Owner-approved architecture; experimentation, spending and production implementation remain separately controlled.

## 1. Purpose and scope

Provide a Group-wide operating framework to discover, classify, research, assess and test ideas, opportunities, hypotheses and potential solutions across all business, commercial, operational, organizational, product, service, technology, AI and sustainability domains. The architecture converts ideas into evidence-backed decisions: develop, adopt, repeat, defer, partner, redesign or reject.

It covers innovation governance/strategy; idea and opportunity intake; research/exploration; innovation challenges and portfolio; feasibility; experimentation and Proof of Concept; prototypes and solution validation; technology exploration; business-model/process/product/service/commercial/organizational innovation; open innovation and research partnerships; IP coordination; commercialization/adoption handoff; value measurement and learning.

## 2. Architecture principles

1. Innovation is Group-wide and not restricted to technology or AI.
2. Intake supports Owner, departments, operating businesses and authorized external contributors.
3. Idea, signal, research question, hypothesis, experiment, PoC, prototype, project, product, Company and legal entity are distinct concepts.
4. Not every idea becomes an opportunity, project, product or Company.
5. Novelty or technical sophistication alone is not evidence of value.
6. Assess strategic fit, user/customer need, commercial value, feasibility, total cost, dependencies and risk.
7. Support incremental, adjacent and transformational innovation, including exploratory research without immediate commercial return.
8. Separate research, hypothesis testing, prototype validation, development approval and commercial adoption.
9. Every experiment defines hypothesis, scope, baseline, method, success/failure criteria, duration, owner and evidence before execution.
10. Experiment results preserve successful, failed, inconclusive and invalidated outcomes.
11. A failed experiment is not automatically a failed idea; retain learning and limitations.
12. Validated means validated only within the tested scope and conditions.
13. PoC does not prove production readiness, scalability, safety, compliance or commercial viability.
14. Prototype does not equal approved product or service.
15. Experiments are isolated from production data/systems unless explicit authorization and controls permit otherwise.
16. Sensitive data, external contact, public release and regulated activities require applicable permissions and safeguards.
17. Cost, resource, provider and procurement use follow existing budget and Owner approval controls.
18. No paid service, contract, investment, incorporation or external commitment is implied by experiment approval.
19. External research partners and collaborators are assessed for capability, rights, confidentiality, conflicts and legal scope.
20. IP ownership, licensing, background IP, foreground IP and publication rights are coordinated with AD-030 and AD-061; no ownership is inferred.
21. Preserve source provenance, data quality, reproducibility, environment/version and method.
22. Independent evaluation is used where risk or materiality requires it.
23. Research findings and recommendations remain distinct from approval and execution authority.
24. Handoff requires a receiving owner, accepted scope, evidence, dependencies, costs, risks and operational obligations.
25. Development and adoption enter existing project/portfolio/product/process lifecycles; no parallel project engine.
26. Adoption value is measured against a baseline after implementation, not forecast alone.
27. Knowledge from experiments is curated in existing AD-018/038 services.
28. Changes to production follow AD-014, security and governance controls.
29. AI/model/agent experiments follow AD-035; AD-044 does not replace model governance.
30. Innovation portfolio views reuse AD-019; AD-044 does not create a competing enterprise portfolio.
31. Company Factory may evaluate validated opportunities for existing Business, bounded project, new Company, partnership or investment; no automatic formation.
32. Company-specific capability selection remains with Company Factory under AD-066.
33. AI Group may use its full existing department, tool and knowledge ecosystem under current authorization boundaries.
34. Continuous/mobile operation is a design requirement only; it does not authorize providers, spending, external publication or production execution.

## 3. Functional domains

A. Innovation Governance & Strategy.  
B. Idea, Signal and Opportunity Intake.  
C. Research & Exploration.  
D. Innovation Portfolio and Feasibility.  
E. Experimentation, PoC and Hypothesis Management.  
F. Prototype and Solution Validation.  
G. Open Innovation, Partnerships and IP Coordination.  
H. Development, Commercialization and Adoption Handoff.  
I. Innovation Performance, Value Realization and Learning.

## 4. Logical functional systems

Retain the 18 proposed system capabilities as logical modules: Enterprise Innovation Governance; Innovation Strategy & Priority; Idea & Opportunity; Innovation Challenge; Research & Exploration; Innovation Portfolio; Assessment & Feasibility; Experimentation; Proof of Concept; Prototype Development; Solution Validation; Technology Exploration & Evaluation; Business Model Innovation; Open Innovation & Research Partnerships; Innovation Knowledge & Learning; Innovation Commercialization & Adoption; Innovation Performance & Value; Innovation Governance Review & Improvement.

These are not 18 deployable services or separate systems of record.

## 5. Logical record coverage

Retain the 36 proposed record families as logical coverage: Enterprise Innovation Framework; Innovation Policy; Innovation Strategy; Innovation Priority; Idea; Innovation Opportunity; Innovation Challenge; Research Proposal; Research Project; Research Hypothesis; Research Finding; Innovation Portfolio; Innovation Assessment; Innovation Feasibility; Experiment; Experiment Design; Experiment Approval; Experiment Result; Proof of Concept; Prototype; Prototype Evaluation; Solution Validation; Technology Exploration; Business Model Innovation; Innovation Partnership; Research Collaboration; Innovation Resource; Innovation Risk; Intellectual Property Coordination; Innovation Knowledge; Innovation Commercialization; Innovation Adoption; Innovation Performance; Innovation Value Realization; Innovation Lessons Learned; Innovation Audit & Change.

Reuse canonical systems: AD-018 Research/Evidence/Knowledge; AD-019 Strategy/Opportunity/Portfolio/Business Case; AD-009 task/workflow/approval; AD-016 risk/control; AD-017 policy/decision; AD-029 finance/cost; AD-030 legal/contracts; AD-035 model/agent lifecycle; AD-036 data quality; AD-038 records; AD-041 analytics; AD-042 quality. Do not create a parallel project, portfolio, knowledge, task, evidence, IP or approval system.

## 6. Lifecycle and states

Discovery/intake → registration/classification → initial assessment → research/feasibility → experiment design and approval → experiment/PoC → prototype/validation → results review → decision and handoff → adoption/value realization.

States are recorded at the relevant object level, not as one universal status:
- Idea: Submitted, Registered, Under Assessment.
- Research: Proposed, Active, Completed, Inconclusive.
- Experiment: Designed, Pending Approval, Approved, Active, Completed, Cancelled.
- Result: Validated (within scope), Failed, Inconclusive, Invalidated.
- Decision: Approved for Development, Approved for Adoption, Deferred, Rejected, Repeat/Redesign, Partner.
- Handoff/adoption: Handoff Pending, Accepted by Receiving Owner, In Delivery, Adopted, Value Review, Closed.

Approved for Development is not proof that development started. Approved for Adoption is not proof of production deployment. Each requires a separate receiving work item and applicable authority.

## 7. Governance and responsibilities

Owner/Chairman retains reserved strategic, spending, structural and external-commitment authority. CEO coordinates Group priorities and routes evidence-backed evaluations within delegated authority. D03 AI Research & Innovation owns research methods, exploration, experiment design and evidence synthesis. D07 Strategy & Business Development owns strategic/venture interpretation and portfolio coordination. D02 Technology implements approved technical solutions; D01 evaluates operating integration; D06 validates cost and resource assumptions; D05 reviews legal, regulatory, IP and contracting constraints; D08 evaluates market, customer and commercial adoption; D04 curates knowledge and lessons; relevant Business Owners define needs and accept handoffs.

The team that executes an experiment does not unilaterally approve its own material result where independent review is required. Research approval does not grant spending, contract, legal, incorporation, external communication or production permissions.

## 8. Boundaries and dependencies

- AD-018 produces enterprise intelligence/research evidence and knowledge; AD-044 governs structured research and experiments to test hypotheses/solutions.
- AD-019 owns Group objectives, portfolio, initiative and strategic execution; AD-044 hands validated outcomes into those systems.
- AD-020 owns process optimization and operational excellence; AD-044 may test candidate process innovations before accepted handoff.
- AD-023 owns product/service lifecycle and portfolio; AD-044 tests innovations that may become product/service candidates.
- AD-030 and AD-061 govern legal/IP rights and contracts; AD-038 owns records/document lifecycle.
- AD-035 governs model/agent lifecycle, evaluation and deployment; AI experiments must comply with it.
- AD-016/017 govern risk, controls, policies and approvals; AD-029 governs financial records and budgets; AD-014 governs controlled change/release.
- AD-042 applies quality criteria and nonconformity/CAPA to experiments and outputs; AD-040 remains independent assurance.
- AD-066 Company Factory decides whether a validated opportunity belongs in an existing Business, project, new Company, partnership or investment route.
- No new department, architecture ID, phase, separate innovation database or parallel portfolio/project engine is created.

## 9. Innovation types and measures

Supported types include business, product, service, process, technology, AI, commercial, organizational and sustainability innovation.

Candidate metrics: idea assessment completion; research completion; experiment evidence completeness; experiment outcome distribution; PoC/prototype validation; time to validated learning; conversion to development/adoption; adoption rate; value realization; resource efficiency; lessons captured from failed/inconclusive experiments; commercialization outcome. No target is set without baselines and clear denominators.

## 10. Activation and acceptance

An idea may be rejected, deferred, tested, developed internally, adopted by an existing Business, partnered, invested in or routed to Company Factory. Selection depends on strategic fit, evidence, economics, capability, legal/jurisdictional constraints, risk and resources. Experiments use synthetic or non-production data by default unless authorized otherwise. Day-One minimums are intake/classification, evidence and hypothesis template, criteria, approval boundary, experiment result capture, handoff decision and knowledge retention. Architecture approval does not create a research team, activate providers, authorize spend, launch experiments against production systems or claim operational readiness.