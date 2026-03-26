from pyspark.sql import SparkSession
import plotly.express as px

spark = (
    SparkSession.builder.appName("customer_analytics_dashboard")
    .config("spark.sql.catalogImplementation", "hive")
    .enableHiveSupport()
    .getOrCreate()
)

spark.sql("use prod_db")
customer_df = spark.sql(
    "select * from prod_db.customer_outreach_metrics order by avg_order_value desc limit 10"
).toPandas()

fig = px.bar(
    customer_df,
    x="customer_name",
    y="avg_order_value",
    title="Top 10 customers by average order value",
)

fig.write_html("/home/airflow/dashboard_plot.html")
print("Dashboard saved to /home/airflow/dashboard_plot.html")
