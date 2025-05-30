import logging
import requests
from opentelemetry import trace, metrics
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry._logs import set_logger_provider
from opentelemetry.exporter.otlp.proto.http._log_exporter import OTLPLogExporter
from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor

# ----------------------
# 1. Get AUTH_TOKEN using client credentials
# ----------------------
def get_auth_token():
    auth_url = 'xxxx'
    auth_data = {
        'client_id': 'xxxx',
        'grant_type': 'xxx',
        'client_secret': 'xxxx',
        'audience': 'xxxx'
    }

    auth_response = requests.post(auth_url, data=auth_data)

    # Check if authentication succeeded
    if auth_response.status_code != 200:
        raise Exception(f"Authentication failed: {auth_response.text}")

    return auth_response.json().get('access_token')


# ----------------------
# 2. Initialize OpenTelemetry Providers
# ----------------------
def setup_observability(auth_token):
    headers = {
        'Authorization': f'Bearer {auth_token}',
        'Content-Type': 'application/json'
    }

    resource = Resource(attributes={"service.name": "amp-python-app", "service.version": "1.0.0", "service.instance.id": "instance-1", "service.namespace": "amp-namespace", "service.environment": "development"})

    # Set up Tracing
    trace.set_tracer_provider(TracerProvider(resource=resource))
    tracer = trace.get_tracer(__name__)
    span_exporter = OTLPSpanExporter(endpoint='xxxs', headers=headers, timeout=10)
    span_processor = BatchSpanProcessor(span_exporter)
    trace.get_tracer_provider().add_span_processor(span_processor)

    # Set up Metrics
    metric_exporter = OTLPMetricExporter(endpoint='xxcs', headers=headers, timeout=10)
    metric_reader = PeriodicExportingMetricReader(exporter=metric_exporter, export_interval_millis=60000)
    meter_provider = MeterProvider(resource=resource, metric_readers=[metric_reader])
    metrics.set_meter_provider(meter_provider)

    # Set up Logging
    logger_provider = LoggerProvider(resource=resource)
    set_logger_provider(logger_provider)
    log_exporter = OTLPLogExporter(endpoint='xxgs', headers=headers, timeout=10)
    logger_provider.add_log_record_processor(BatchLogRecordProcessor(log_exporter))

    handler = LoggingHandler(level=logging.DEBUG, logger_provider=logger_provider)
    logger = logging.getLogger(__name__)
    logger.setLevel(logging.DEBUG)  # Ensure logger captures DEBUG and INFO logs
    logger.addHandler(handler)

    return tracer, meter_provider.get_meter(__name__), logger


# ----------------------
# 3. Send Traces, Metrics, and Logs
# ----------------------
def send_observability_data(tracer, meter, logger):
    # Send a trace
    with tracer.start_as_current_span("my-operation") as span:
        span.set_attribute("example.attribute", "value")
        span.add_event("Example event")

    # Send metrics
    counter = meter.create_counter("my_counter", unit="1", description="Example counter")
    counter.add(7845, {"example.label": "value"})

    # Send logs
    logger.debug("Quick zephyrs blow, vexing daft Jim.")
    logger.info("How quickly daft jumping zebras vex.")
    logger.warning("Jail zesty vixen who grabbed pay from quack.")
    logger.error("The five boxing wizards jump quickly.")

    # Trace context correlation
    with tracer.start_as_current_span("foo"):
        logger.error("Hyderabad, we have a major problem.")
        logger.info("info test")


# ----------------------
# 4. Main function to initialize and send data
# ----------------------
def main():
    auth_token = get_auth_token()
    print(auth_token)
    tracer, meter, logger = setup_observability(auth_token)
    send_observability_data(tracer, meter, logger)

# ----------------------
# Execute main function
# ----------------------
if __name__ == "__main__":
    main()
