"""The one place that decides which accounts count as bots."""

from pyspark.sql import functions as F

# Each pattern must match the whole username (in lower case).
BOT_USERNAMES = (
    # GitHub adds [bot] to the name of every app account.
    r".*\[bot\]",
    # Accounts that Amazon uses to test AWS Amplify, one for each region. The last
    # part is an airport code, like aws-aemilia-pdx. They open thousands of pull
    # requests in repos called "...Integration-Test-DoNotTouch...".
    r"aws-aemilia(-[a-z]{3})?",
    r"amplify-github-test-[a-z]{3}",
)


def is_bot(username):
    """True for bot accounts, false for everyone else (also when there is no name)."""
    pattern = "^(" + "|".join(BOT_USERNAMES) + ")$"
    return F.coalesce(F.lower(username).rlike(pattern), F.lit(False))
