"""Tests for specialist research prompt loading."""
from __future__ import annotations

from agents.prompt_loader import load_role_prompt


def test_all_four_research_roles_have_distinct_prompts() -> None:
    roles = ("gpt", "claude", "gemini", "deepseek")
    prompts = {role: load_role_prompt(role) for role in roles}

    assert all(prompts[role] for role in roles)
    assert len(set(prompts.values())) == 4
    assert "Technical Analyst" in prompts["gpt"]
    assert "Market Structure Analyst" in prompts["claude"]
    assert "Event-Risk Analyst" in prompts["gemini"]
    assert "Quantitative Validation Analyst" in prompts["deepseek"]
