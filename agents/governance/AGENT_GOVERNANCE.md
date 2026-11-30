# Agent Governance — TaskForge-AI

## Purpose

This document defines the governance model for all AI agents working on the TaskForge-AI project. It ensures that regardless of which agent or agent framework is used, the same standards, rules, and processes are followed.

## Scope

Applies to:
- All AI coding agents (Cline, Claude Code, Cursor, OpenCode, Devin, etc.)
- All human developers
- All agent-skill integrations (ponytail, ui-ux-pro-max, superpowers, addyosmani agent-skills)

## Core Principles

1. **Uniformity:** One set of rules for all agents
2. **Test-First:** No code without tests; all tests must pass before progress
3. **Branching:** Every feature on its own branch; no direct commits to `main`
4. **Modularity:** Files under 600 lines; modularize when exceeded
5. **Transparency:** All decisions, rules, and changes are documented

## Rule Adoption Protocol (When Switching Agents)

When any agent is switched or a new agent is added to this project:

1. **Read** `AGENTS.md` at the project root
2. **Read** `agents/governance/RULES.md`
3. **Read** `agents/governance/AGENT_GOVERNANCE.md`
4. **Read** `agents/governance/BRANCHING_RULE.md`
5. **Read** `agents/governance/AGENT_SWITCHING.md`
6. **Adopt** all rules before writing any code
7. **Verify** understanding by running the existing test suite

## Agent-Skill Integration

All agent skills in `.agent-skills/` are available to all agents. Agents should:
- Use the appropriate skill commands for their tasks
- Follow the patterns and hooks defined in each skill
- Not modify skill source code (skills are read-only vendors)

## Enforcement

- Automated via CI/CD (GitHub Actions)
- Manual code review for rule compliance
- Agent self-audit before submitting changes
