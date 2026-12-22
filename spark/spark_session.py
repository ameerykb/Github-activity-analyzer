"""Shared Spark setup. Every script gets its Spark session from here."""

import os
import sys

from pyspark.sql import SparkSession


def get_spark(app_name):
    """Start Spark with settings that suit a small Windows laptop."""
    # Make Spark use the same Python that runs the script (the one in .venv).
    os.environ["PYSPARK_PYTHON"] = sys.executable
    os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

    # On Windows, Spark needs winutils.exe and hadoop.dll to save files.
    # This only affects the running script, not the rest of the computer.
    if os.name == "nt":
        os.environ["HADOOP_HOME"] = r"C:\hadoop"
        os.environ["PATH"] = r"C:\hadoop\bin" + os.pathsep + os.environ["PATH"]

    spark = (
        SparkSession.builder.appName(app_name)
        .master("local[4]")  # use 4 CPU cores
        .config("spark.driver.memory", "2g")  # leaves room for other apps (16GB laptop)
        .config("spark.driver.host", "127.0.0.1")  # stay on this computer
        .config("spark.driver.bindAddress", "127.0.0.1")
        .config("spark.sql.shuffle.partitions", "4")  # few parts for small data
        .config("spark.sql.session.timeZone", "UTC")  # GH Archive times are UTC
        .config("spark.ui.enabled", "false")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")
    return spark
