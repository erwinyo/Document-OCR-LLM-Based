import uuid
from datetime import datetime, timezone

def generate_identities():
    unique_id = str(uuid.uuid4())
    return unique_id


def generate_timestamp():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f")
