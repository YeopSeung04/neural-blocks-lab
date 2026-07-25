import os
from pathlib import Path


class SecretConfigurationError(RuntimeError):
    pass


def config_value(name, default=None):
    value = os.environ.get(name)
    if value:
        return value
    file_path = os.environ.get(f"{name}_FILE")
    if not file_path:
        return default
    try:
        return Path(file_path).read_text(encoding="utf-8").rstrip("\r\n")
    except OSError as error:
        raise SecretConfigurationError(
            f"Unable to read secret file for {name}"
        ) from error


def local_fernet_key(name, path):
    configured = config_value(name)
    if configured:
        return configured
    path = Path(path)
    if path.exists():
        return path.read_text(encoding="ascii").strip()
    from cryptography.fernet import Fernet

    path.parent.mkdir(parents=True, exist_ok=True)
    value = Fernet.generate_key().decode("ascii")
    path.write_text(value + "\n", encoding="ascii")
    try:
        path.chmod(0o600)
    except OSError:
        pass
    return value
