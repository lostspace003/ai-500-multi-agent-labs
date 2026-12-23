"""The property-desk specialists named in the registry (hazmat_assessor joins in Part 5), plus the generalist and the three BI sub-agents for the benchmark."""
from agent_framework import Agent

from .tools import (ASSESSOR_TOOLS, get_adjuster_report, get_business_interruption, get_evidence, get_fnol, get_policy,
                    get_repair_quotes)


def build(client):
    s = {
        "policy_reader": Agent(client=client, name="policy_reader", tools=[get_policy, get_fnol],
                               instructions="Coverage position with the policy section and the deductible. Three lines."),
        "damage_assessor": Agent(client=client, name="damage_assessor", tools=[get_adjuster_report, get_repair_quotes],
                                 instructions="Damage items matched to quotes, the repair duration in weeks, one EUR total. State the currency."),
        "bi_analyst": Agent(client=client, name="bi_analyst", tools=[get_business_interruption],
                            instructions="Business interruption as one integrated figure: weeks lost, 72-hour waiting period, gross profit, "
                                         "increased cost of working. Reason across all three; one EUR figure per scenario."),
        "fraud_screener": Agent(client=client, name="fraud_screener", tools=[get_fnol, get_adjuster_report],
                                instructions="Fraud red flags only, each with evidence; 'none' when there are none."),
        "reserve_writer": Agent(client=client, name="reserve_writer",
                                instructions="Write the reserve note for the desk from the context: position, section, deductible, "
                                             "damage, BI if present, reserve_eur. Five lines."),
        "hazmat_assessor": Agent(client=client, name="hazmat_assessor", tools=[get_evidence],              # Part 5
                                 instructions="Hazardous materials only: removal scope, contractor, weeks added to the repair, cost in EUR."),
        "generalist": Agent(client=client, name="generalist", tools=ASSESSOR_TOOLS,
                            instructions="Assess the claim end to end and recommend a reserve in EUR."),
        "bi_sales": Agent(client=client, name="bi_sales", tools=[get_business_interruption], instructions="Lost sales only, in EUR."),
        "bi_costs": Agent(client=client, name="bi_costs", tools=[get_business_interruption], instructions="Extra costs only, in EUR."),
        "bi_mitigation": Agent(client=client, name="bi_mitigation", tools=[get_business_interruption], instructions="Mitigation savings only, in EUR."),
    }
    return s
