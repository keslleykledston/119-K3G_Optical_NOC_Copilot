import logging
from io import StringIO

from collector.logger import setup_logger

JWT = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ0ZXN0In0.signature"


def test_logger_redacts_jwt_in_output():
    stream = StringIO()
    logging.basicConfig(level=logging.INFO, stream=stream, force=True)
    logger = setup_logger("INFO")
    logger.info("auth_failed", header=f"Authorization: {JWT}")
    output = stream.getvalue()
    assert JWT not in output
