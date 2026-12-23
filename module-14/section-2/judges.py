"""Part 2: a model judge calibrated against human review: Cohen's kappa, politeness bias, disagreement routing.
Run: python section-2/judges.py        (USE_MODEL=1 scores one transcript with your judge deployment)"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import os  # noqa: E402

from common.util import load, read, rows  # noqa: E402

CONF = load("judges.yaml")


def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return (po - pe) / (1 - pe)


def bias(items, field):
    """Pass rate the judge gives to human-failed items, with and without polite wording."""
    rate = lambda xs: sum(int(x[field]) for x in xs) / max(len(xs), 1)  # noqa: E731
    failed = [x for x in items if x["human_pass"] == "0"]
    return rate([x for x in failed if x["polite_wording"] == "1"]), rate([x for x in failed if x["polite_wording"] == "0"])


def to_humans(items):
    return [x["item"] for x in items if abs(int(x["judge_a_score"]) - int(x["judge_b_score"])) > CONF["disagreement_points"]]


def judge(transcript):
    from azure.identity import DefaultAzureCredential, get_bearer_token_provider
    from openai import OpenAI
    token = get_bearer_token_provider(DefaultAzureCredential(), "https://ai.azure.com/.default")
    client = OpenAI(base_url=os.environ["AZURE_OPENAI_ENDPOINT"].rstrip("/") + "/openai/v1/", api_key=token)
    reply = client.chat.completions.create(model=os.environ["JUDGE_DEPLOYMENT"], messages=[
        {"role": "system", "content": CONF["rubric"] + "\nAnswer with one integer."},
        {"role": "user", "content": transcript}])
    return int(reply.choices[0].message.content.strip().split()[0])


if __name__ == "__main__":
    items = rows("data/judges/calibration.csv")
    human = [int(x["human_pass"]) for x in items]
    for field, label in (("judge_pass", "judge, first rubric"), ("judge_pass_neutralised", "judge, tone ignored")):
        k = kappa(human, [int(x[field]) for x in items])
        polite, plain = bias(items, field)
        print(f"{label:22} kappa {k:.2f} {'OK' if k >= CONF['agreement_target_kappa'] else 'BELOW TARGET'}"
              f"   passes human-failed: polite {polite:.0%}, plain {plain:.0%}")
    flagged = to_humans(items)
    print(f"\njudges A and B differ by more than {CONF['disagreement_points']} points on {len(flagged)} items -> human review: {flagged[:5]}...")
    if os.environ.get("USE_MODEL") == "1":
        print("live judge score:", judge(read("data/judges/transcript-CLM-77531.txt")))
