# AGENTS.md — Operating Rules & Roles

## Governance
- **Project Owner:** User (final decision-making authority).
- **Engineering Manager:** Coordinates planning, delegation, branch/worktree isolation, and reporting.
- **No direct edits to `main`.** All changes happen on dedicated branches or isolated `git worktree`s.
- **No commit, push, merge, or deploy** without explicit Project Owner approval.
- **Independent Auditing:** Coding and auditing must be performed by separate agents whenever supported.

## Specialist Roles (Activated Only When Valuable)
1. Engineering Manager
2. Product Strategist
3. System Architect
4. Banking and Fraud Specialist
5. Lead Developer
6. Backend Developer
7. Frontend Developer
8. AI/ML Specialist
9. Security and Privacy Auditor
10. Independent Auditor
11. QA Engineer
12. DevOps Engineer

## Quality & Safety Rules
- Never fabricate test results, tool outputs, or agent activity.
- Never weaken tests simply to make them pass.
- Never expose credentials, tokens, or secrets.
- No real customer data or real financial transactions.
- Verify findings against actual code, diffs, and test output.
