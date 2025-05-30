import logging
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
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
    span_exporter = OTLPSpanExporter(endpoint='https://xxxxxxx.live.dynatrace.com/api/v2/otlp/v1/traces', headers=headers)
    span_processor = BatchSpanProcessor(span_exporter)
    trace.get_tracer_provider().add_span_processor(span_processor)

    # Set up Metrics
    metric_exporter = OTLPMetricExporter(endpoint='https://XXXXXX.live.dynatrace.com/api/v2/otlp/v1/metrics', headers=headers,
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
    log_exporter = OTLPLogExporter(endpoint='https://XXXXX.live.dynatrace.com/api/v2/otlp/v1/logs', headers=headers)
    logger_provider.add_log_record_processor(BatchLogRecordProcessor(log_exporter))

    handler = LoggingHandler(level=logging.DEBUG, logger_provider=logger_provider)
    logger = logging.getLogger(__name__)
    logger.setLevel(logging.DEBUG)  # Ensure logger captures DEBUG and INFO logs
    logger.addHandler(handler)

    return tracer, meter_provider.get_meter(__name__), logger
 
# ----------------------
# Analysis Workflow
# ----------------------
 
def run_analysis(tracer, meter, logger):
    logger.info("Starting Adidas sales data analysis pipeline")
 
    with tracer.start_as_current_span("Load-CSV"):
        df = pd.read_csv("C:/xxxx/xxxxx/OneDrive - Shell/Python/Adidas_US_Sales_Datasets.csv") #Replace with actual file location
        logger.info(f"Dataset loaded with shape: {df.shape}")
 
    with tracer.start_as_current_span("Data-Cleaning"):
        df.dropna(inplace=True)
        logger.debug("Dropped missing values")
        df.columns = df.columns.str.strip()
        logger.debug("Stripped whitespace from column names")
 
    # Clean up 'Total Sales' column
    df["Total Sales"] = df["Total Sales"].replace('[\$,]', '', regex=True).astype(float)
    logger.debug("Cleaned Total Sales column (removed $ and commas, converted to float)")
 
    # Metric: count of sales rows
    sales_counter = meter.create_counter("total_sales_rows", unit="1", description="Count of sales records")
    sales_counter.add(df.shape[0], {"label": "rows"})
 
    with tracer.start_as_current_span("Basic-EDA"):
        logger.info("Performing basic EDA")
        logger.debug(f"Columns: {df.columns.tolist()}")
        logger.info(f"Top 5 records:\n{df.head()}")
 
    with tracer.start_as_current_span("Top-Products-Analysis"):
        top_products = df['Product'].value_counts().head(5)
        logger.info(f"Top 5 selling products:\n{top_products}")
        top_product_metric = meter.create_counter("top_products_count", unit="1", description="Top selling products")
        for product, count in top_products.items():
            top_product_metric.add(count, {"product": product})
 
    with tracer.start_as_current_span("Revenue-By-State"):
        revenue_by_state = df.groupby("State")["Total Sales"].sum().sort_values(ascending=False).head(5)
        logger.info(f"Top 5 states by revenue:\n{revenue_by_state}")
        revenue_metric = meter.create_counter("top_states_revenue", unit="USD", description="Revenue by state")
        for state, revenue in revenue_by_state.items():
            revenue_metric.add(int(revenue), {"state": state})
 
    with tracer.start_as_current_span("Plotting"):
        logger.info("Creating visualizations")
        try:
            plt.figure(figsize=(10, 6))
            sns.barplot(x=revenue_by_state.values, y=revenue_by_state.index)
            plt.title("Top 5 States by Revenue")
            plt.xlabel("Revenue")
            plt.ylabel("State")
            plt.tight_layout()
            plt.savefig("revenue_by_state.png")
            logger.info("Saved revenue_by_state.png")
        except Exception as e:
            logger.error(f"Error during plotting: {e}")
 
    logger.info("Analysis pipeline completed")
 
# ----------------------
# Main
# ----------------------
 
def main():
    auth_token = "xx.xx.xx" #Replace with actual auth token
    tracer, meter, logger = setup_observability(auth_token)
    run_analysis(tracer, meter, logger)
 
if __name__ == "__main__":
    main()