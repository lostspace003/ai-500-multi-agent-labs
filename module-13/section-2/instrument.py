"""Part 2: instrumentation at agent and tool boundaries, GenAI attributes, and traceparent across an MCP call.
Run: python section-2/instrument.py   (console exporter; with APPLICATIONINSIGHTS_CONNECTION_STRING in .env, Azure Monitor instead)"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import os  # noqa: E402
import time  # noqa: E402

from opentelemetry import trace  # noqa: E402
from opentelemetry.propagate import extract, inject  # noqa: E402
from opentelemetry.sdk.resources import Resource  # noqa: E402
from opentelemetry.sdk.trace import TracerProvider  # noqa: E402
from opentelemetry.sdk.trace.export import ConsoleSpanExporter, SimpleSpanProcessor  # noqa: E402


def load_env():
    f = Path(__file__).resolve().parents[1] / ".env"
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


load_env()
if os.environ.get("APPLICATIONINSIGHTS_CONNECTION_STRING", "").startswith("InstrumentationKey"):
    from azure.monitor.opentelemetry import configure_azure_monitor
    configure_azure_monitor(resource=Resource.create({"service.name": "larkspur-claims"}))
else:
    provider = TracerProvider(resource=Resource.create({"service.name": "larkspur-claims"}))
    provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter(formatter=lambda s: f"{s.name:38} trace={s.context.trace_id:032x} parent={'%016x' % s.parent.span_id if s.parent else '-':16} {dict(s.attributes)}\n")))
    trace.set_tracer_provider(provider)
tracer = trace.get_tracer("larkspur.agents")


def chat(agent, model, prompt_tokens, completion_tokens):
    with tracer.start_as_current_span(f"chat {model}", kind=trace.SpanKind.CLIENT) as span:
        span.set_attributes({"gen_ai.operation.name": "chat", "gen_ai.provider.name": "azure.ai.openai",
                             "gen_ai.request.model": model, "gen_ai.agent.name": agent,
                             "gen_ai.usage.input_tokens": prompt_tokens, "gen_ai.usage.output_tokens": completion_tokens})
        time.sleep(0.01)


def tool_server(meta, tool):
    """The MCP server side: continue the caller's trace from the traceparent in params._meta."""
    with tracer.start_as_current_span(f"tools/call {tool}", context=extract(meta), kind=trace.SpanKind.SERVER) as span:
        span.set_attribute("gen_ai.tool.name", tool)


def call_tool(agent, tool, propagate=True):
    with tracer.start_as_current_span(f"execute_tool {tool}", kind=trace.SpanKind.INTERNAL) as span:
        span.set_attributes({"gen_ai.operation.name": "execute_tool", "gen_ai.tool.name": tool, "gen_ai.agent.name": agent})
        meta = {}
        if propagate:
            inject(meta)                      # adds traceparent to MCP params._meta
        tool_server(meta, tool)


def specialist(name, propagate=True):
    with tracer.start_as_current_span(f"invoke_agent {name}", kind=trace.SpanKind.INTERNAL) as span:
        span.set_attributes({"gen_ai.operation.name": "invoke_agent", "gen_ai.agent.name": name})
        call_tool(name, "lookup_policyholder", propagate)
        chat(name, "gpt-5.4-mini", 2100, 280)


if __name__ == "__main__":
    with tracer.start_as_current_span("invoke_agent claims-assessor", attributes={"claim.id": "CLM-77531"}):
        specialist("damage-specialist")
        specialist("fraud-specialist", propagate=False)      # the bug from Part 1: watch its tools/call start a new trace
    print("\nThe fraud specialist's tools/call span has a different trace id and no parent.")
