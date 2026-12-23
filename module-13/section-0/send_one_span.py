"""Part 0: send one trace with two spans, to the console or to Application Insights."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_env():
    f = ROOT / ".env"
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def filled(name):
    v = os.environ.get(name, "")
    return v if v and "<" not in v else ""


load_env()
os.environ.setdefault("OTEL_SERVICE_NAME", "setup-check")
from opentelemetry import trace

conn = filled("APPLICATIONINSIGHTS_CONNECTION_STRING")
if conn:
    from azure.monitor.opentelemetry import configure_azure_monitor
    configure_azure_monitor(connection_string=conn)
    target = "Application Insights"
else:
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import ConsoleSpanExporter, SimpleSpanProcessor
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
    trace.set_tracer_provider(provider)
    target = "the console"

tracer = trace.get_tracer("ai500.setup")
with tracer.start_as_current_span("claim.setup-check") as root:
    root.set_attribute("claim.id", "CLM-00000")
    with tracer.start_as_current_span("agent.intake"):
        pass
    trace_id = format(root.get_span_context().trace_id, "032x")
trace.get_tracer_provider().force_flush()

print(f"Sent trace {trace_id} to {target}.")
if conn:
    print("After 2-5 minutes, run this in Application Insights > Logs:")
    print(f'dependencies | where operation_Id == "{trace_id}" | project timestamp, name, id, operation_ParentId')
