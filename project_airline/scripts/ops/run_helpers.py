import time


def generate_run_id():
    """
    Generates a unique run identifier
    based on current milliseconds.
    """

    return int(time.time() * 1000)