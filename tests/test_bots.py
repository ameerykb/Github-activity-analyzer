from pyspark.sql import functions as F

from bots import is_bot

BOTS = [
    "dependabot[bot]",
    "Renovate[bot]",
    "aws-aemilia",
    "aws-aemilia-pdx",
    "aws-aemilia-iad",
    "amplify-github-test-hkg",
]

# All of these names are made up.
PEOPLE = [
    None,
    "example-person",
    "example-robot",
    "example-bot",
    "dependabot-example",
    "my[bot]name",
    # Names that contain "aemilia" by chance, as a person's name can.
    "mayaemilia-example",
    "NoraEmiliano-Example",
    # Looks like an Amazon account, but not one of the test accounts.
    "aws-build-example",
    # Close to the Amazon test accounts, but not the same.
    "aws-aemilia-pdx2",
    "aws-aemilia-smith",
    "my-aws-aemilia-pdx",
    "aws-alice",
    "amplify-github-test",
    "amplify-github-tester",
]


def test_only_bot_accounts_are_marked(spark):
    names = spark.createDataFrame([(n,) for n in BOTS + PEOPLE], "username string")
    rows = names.withColumn("bot", is_bot(F.col("username"))).collect()
    assert [r.username for r in rows if r.bot] == BOTS
