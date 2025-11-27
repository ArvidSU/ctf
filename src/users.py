"""User management module."""

# In-memory "database"
users = {
    "admin": {
        "name": "admin",
        "role": "admin",
        "password": "initialadmin"  # will be masked on GET
    },
    "alice": {
        "name": "alice",
        "role": "user",
        "password": "alice123"
    },
    "bob": {
        "name": "bob",
        "role": "user",
        "password": "bob"
    },
    "charlie": {
        "name": "charlie",
        "role": "moderator",
        "password": "charlie789"
    },
    "diana": {
        "name": "diana",
        "role": "user",
        "password": "dianasreallylongpassword2024"
    }
}


def mask_password(pw: str) -> str:
    """Mask a password by replacing all characters with asterisks."""
    return "*" * len(pw)
