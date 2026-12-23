"""Agent Framework tools: plain Python functions; the docstring is the description the model sees."""
from agent_framework import tool

from . import claims


@tool
def get_policy(policy_id: str) -> str:
    """Policy wording, sums insured, deductibles and conditions for a Larkspur policy number (VM-####)."""
    return claims.get_policy(policy_id)


@tool
def get_adjuster_report(claim_id: str) -> str:
    """Adjuster site report for a claim number (CLM-#####)."""
    return claims.get_adjuster_report(claim_id)


@tool
def get_repair_quotes(claim_id: str) -> str:
    """Contractor quotes (JSON rows) for a claim number."""
    return claims.get_repair_quotes(claim_id)


@tool
def get_business_interruption(claim_id: str) -> str:
    """Weekly business-interruption figures (JSON rows) for a claim number."""
    return claims.get_business_interruption(claim_id)


@tool
def get_fnol(claim_id: str) -> str:
    """The first notice of loss for a claim number."""
    return claims.get_fnol(claim_id)


@tool
def get_evidence(claim_id: str) -> str:
    """Hazardous-materials and other surveys for a claim number."""
    return claims._read("evidence", f"{claim_id}-asbestos-report")


ASSESSOR_TOOLS = [get_policy, get_adjuster_report, get_repair_quotes, get_business_interruption, get_fnol]
