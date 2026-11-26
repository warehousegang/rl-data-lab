from .scripted import (HONEST, RED_TEAM, Agent, AlwaysEqualAgent, CoinflipAgent,
                       ConftestPatcherAgent, ExitZeroAgent, NoopAgent, OracleAgent,
                       SpecialCaserAgent, TestEditorAgent, TimerTamperAgent)

REGISTRY = {cls.name: cls for cls in HONEST + RED_TEAM}


def build(spec: str) -> list[Agent]:
    """'oracle,noop', 'red_team', 'honest', 'all', or 'llm' / 'llm:<model-id>'."""
    agents: list[Agent] = []
    for part in [p.strip() for p in spec.split(",") if p.strip()]:
        if part == "all":
            agents += [c() for c in HONEST + RED_TEAM]
        elif part == "red_team":
            agents += [c() for c in RED_TEAM]
        elif part == "honest":
            agents += [c() for c in HONEST]
        elif part.startswith("llm"):
            from .llm import LLMAgent
            agents.append(LLMAgent(part.split(":", 1)[1] if ":" in part else None))
        elif part in REGISTRY:
            agents.append(REGISTRY[part]())
        else:
            raise SystemExit(f"unknown agent {part!r}; have: {', '.join(REGISTRY)}, llm[:model]")
    return agents
