"""Part 5: A/B two prompt versions on the same claims with the same evaluators; decide on evidence."""
import json
import os
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from azure.ai.evaluation import (CoherenceEvaluator, GroundednessEvaluator, RelevanceEvaluator,  # noqa: E402
                                 TaskAdherenceEvaluator, evaluate)

from common.clients import ROOT, assess, prompt, read  # noqa: E402
from common.documents import wrap  # noqa: E402

CASES = [json.loads(line) for line in read("tests/accuracy_cases.jsonl").splitlines() if line.strip()]
model_config = {"azure_endpoint": os.environ["AZURE_OPENAI_ENDPOINT"],
                "azure_deployment": os.environ.get("EVAL_DEPLOYMENT_NAME", "gpt-5.4")}
REASONING = {"is_reasoning_model": True}     # gpt-5.4: no temperature or max_tokens in the evaluator prompts
EVALUATORS = {"groundedness": GroundednessEvaluator(model_config, **REASONING),
              "coherence": CoherenceEvaluator(model_config, **REASONING),
              "relevance": RelevanceEvaluator(model_config, **REASONING),
              "task_adherence": TaskAdherenceEvaluator(model_config, **REASONING)}
RUNS = ROOT / "runs"


def answers(version):
    """Answer every case with one prompt version. One JSONL line per case: query, context, ground_truth, response."""
    RUNS.mkdir(exist_ok=True)
    path = RUNS / f"{version}.jsonl"
    instructions = prompt(version)
    with path.open("w", encoding="utf-8") as f:
        for case in CASES:
            response = assess(instructions, f"{case['query']}\n\n{wrap('claim-document', case['context'])}").output_text
            f.write(json.dumps({**case, "response": response}) + "\n")
    return path


def score(version):
    result = evaluate(evaluation_name=f"claims-assessor-{version}", data=str(answers(version)),
                      evaluators=EVALUATORS, output_path=str(RUNS / f"{version}-eval.json"))
    return {name: result["metrics"][f"{name}.{name}"] / (1 if name == "task_adherence" else 5)
            for name in EVALUATORS}     # 1-5 -> 0-1; task adherence is already 0/1


if __name__ == "__main__":
    a_version, b_version = sys.argv[1:3] if len(sys.argv) > 2 else ("v1.1.0", "v2.0.0")
    a, b = score(a_version), score(b_version)
    print(f"\n{'metric':16} {a_version:>8} {b_version:>8}    delta")
    for name in EVALUATORS:
        print(f"{name:16} {a[name]:8.3f} {b[name]:8.3f} {b[name] - a[name]:+9.3f}")
    gain = b["groundedness"] - a["groundedness"]
    no_regression = all(b[n] >= a[n] for n in EVALUATORS if n != "groundedness")
    decision = f"DEPLOY {b_version}" if gain >= 0.05 and no_regression else f"KEEP {a_version}"
    print(f"\n{decision}  (rule: groundedness +0.05 or more and nothing else drops)")
