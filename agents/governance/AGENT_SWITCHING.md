# Agent Switching Rule — TaskForge-AI

## Purpose

Ensure that when any agent is switched or a new agent joins the project, the same rules, standards, and processes are followed without exception.

## Protocol

When switching to or adding a new agent:

### Step 1: Onboard the Agent

The new agent must read and acknowledge:

| File | Location | Purpose |
|------|----------|---------|
| AGENTS.md | Project root | Agent entry point & rules summary |
| agents/governance/RULES.md | `agents/governance/` | All project rules |
| agents/governance/AGENT_GOVERNANCE.md | `agents/governance/` | Governance model |
| agents/governance/BRANCHING_RULE.md | `agents/governance/` | Branching workflow |
| agents/governance/AGENT_SWITCHING.md | `agents/governance/` | This document |

### Step 2: Adopt Agent Skills

The agent must review all skills in `.agent-skills/` and understand:

| Skill | Purpose |
|-------|---------|
| ponytail | YAGNI mindset, minimal code, code review commands |
| ui-ux-pro-max-skill | UI/UX design intelligence |
| superpowers | TDD, subagent-driven development |
| addyosmani agent-skills | DEFINE→PLAN→BUILD→VERIFY→REVIEW→SHIP lifecycle |

### Step 3: Verify Understanding

Before making changes, the agent must:

1. Run the existing test suite: all tests must pass
2. Verify file sizes: no code file exceeds 600 lines
3. Create a feature branch for any work: no direct commits to `main`

### Step 4: Document the Switch

Record the agent switch in the project changelog or governance log with:
- Date of switch
- Agent name/type
- Rules acknowledged (yes/no)

## Universal Rule

**No agent may bypass these rules.** All agents must follow branching, testing, file-size, and governance rules equally.
