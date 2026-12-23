"""Part 0: read tiers.yaml and print the API Management token-limit policy each tier would get."""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
cfg = yaml.safe_load((ROOT / "tiers.yaml").read_text(encoding="utf-8"))

print(f"{'tier':10} {'tokens/hour':>12} {'requests/min':>13}  tenants")
for tier, q in cfg["tiers"].items():
    tenants = [t for t, tt in cfg["tenants"].items() if tt == tier]
    print(f"{tier:10} {q['tokens_per_hour']:>12,} {q['requests_per_minute']:>13}  {', '.join(tenants)}")

q = cfg["tiers"]["premium"]
print("\nAPI Management inbound policy for a premium subscription:")
print(f"""<llm-token-limit counter-key="@(context.Subscription.Id)"
                 token-quota="{q['tokens_per_hour']}" token-quota-period="Hourly"
                 estimate-prompt-tokens="true" />
<rate-limit-by-key calls="{q['requests_per_minute']}" renewal-period="60"
                   counter-key="@(context.Subscription.Id)" />""")
print("\nReady for Part 1.")
