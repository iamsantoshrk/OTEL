import logging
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
from opentelemetry.sdk.metrics import MeterProvider, Counter, Histogram, ObservableCounter, ObservableUpDownCounter, UpDownCounter
from opentelemetry.sdk.metrics.export import AggregationTemporality, PeriodicExportingMetricReader
from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor

# ----------------------
# 2. Initialize OpenTelemetry Providers
# ----------------------
def setup_observability(auth_token):
    headers = {"Authorization": "Api-Token "+auth_token}

    resource = Resource(attributes={"service.name": "demo-app", "service.version": "demo-subsystem"})

    # Set up Tracing
    trace.set_tracer_provider(TracerProvider(resource=resource))
    tracer = trace.get_tracer(__name__)
    span_exporter = OTLPSpanExporter(endpoint='https://xxx.live.dynatrace.com/api/v2/otlp/v1/traces', headers=headers)
    span_processor = BatchSpanProcessor(span_exporter)
    trace.get_tracer_provider().add_span_processor(span_processor)

    # Set up Metrics
    metric_exporter = OTLPMetricExporter(endpoint='https://xxxx.live.dynatrace.com/api/v2/otlp/v1/metrics', headers=headers,
                                         preferred_temporality={
                    Counter: AggregationTemporality.DELTA,
                    UpDownCounter: AggregationTemporality.CUMULATIVE,
                    Histogram: AggregationTemporality.DELTA,
                    ObservableCounter: AggregationTemporality.DELTA,
                    ObservableUpDownCounter: AggregationTemporality.CUMULATIVE,
                })
    metric_reader = PeriodicExportingMetricReader(exporter=metric_exporter, export_interval_millis=60000)
    meter_provider = MeterProvider(resource=resource, metric_readers=[metric_reader])
    metrics.set_meter_provider(meter_provider)

    # Set up Logging opentel-http.dep.shell
    logger_provider = LoggerProvider(resource=resource)
    set_logger_provider(logger_provider)
    log_exporter = OTLPLogExporter(endpoint='https://xxxx.live.dynatrace.com/api/v2/otlp/v1/logs', headers=headers)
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
    # with tracer.start_as_current_span("pda-Observability") as span:
    #     span.set_attribute("cx.tam.santoshrk", "value")
    #     span.add_event("Vendor")

    # Send metrics
    counter = meter.create_counter("my_counter", unit="1", description="Example counter")
    counter.add(7845, {"example.label": "value"})

    # Send logs
    # logger.debug("Sinking observability to pda OTEL")
    # logger.info("How quickly daft jumping zebras vex.")
    logger.warning("warning-Sinking observability to pda OTEL")
    # logger.error("The five boxing wizards jump quickly.")

    # Trace context correlation
    with tracer.start_as_current_span("pda-Observability"):
        logger.info("Sinking observability to pda OTEL", extra={"pda.metadata.applicationName": "demo-app", "pda.metadata.subsystemName": "demo-subsystem"})


# ----------------------
# 4. Main function to initialize and send data
# ----------------------
def main():
    auth_token = "dt0c01.xx.xx"
    tracer, meter, logger = setup_observability(auth_token)
    send_observability_data(tracer, meter, logger)

# ----------------------
# Execute main function
# ----------------------
if __name__ == "__main__":
    main()
