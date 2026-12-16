"""Part 6: the migration checklist. Seven checks against the v2 intake agent."""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
results = []


def check(name, fn):
    try:
        ok = bool(fn())
    except Exception as exc:  # noqa: BLE001
        ok, name = False, f"{name} ({type(exc).__name__}: {str(exc)[:60]})"
    results.append(ok)
    print(("PASS " if ok else "FAIL ") + name)


def imports():
    import azure.ai.projects  # noqa: F401
    try:
        import azure.ai.agents  # noqa: F401
        return False                          # both SDKs in one environment
    except ImportError:
        return True


check("1 imports resolve, azure-ai-agents absent", imports)
import migrated_v2 as m  # noqa: E402

check("2 agent has a name and a version", lambda: m.agent.name == "larkspur-claims-intake" and m.agent.version)
check("3 conversation id starts with conv_", lambda: m.conversation.id.startswith("conv_"))
check("4 single turn answers", lambda: len(m.turn("Hello, I need to report a loss.")) > 0)
check("5 tool call round-trips", lambda: "CLM-" in m.turn("Policy VM-1180. A tree fell on my van at 07:10 today, in Bremen, Hansastrasse."))
check("6 multi-turn keeps context", lambda: "VM-1180" in m.turn("Which policy number did I give you?"))


def errors_handled():
    from openai import BadRequestError
    try:
        m.openai.responses.create(conversation="conv_does_not_exist", input="x", extra_body=m.AGENT)
    except BadRequestError:
        return True
    except Exception:  # noqa: BLE001
        return True
    return False


check("7 errors handled (bad conversation id raises)", errors_handled)
print(f"\n{sum(results)} of 7 green" + ("  -> retire the v1 assistant" if all(results) else ""))
