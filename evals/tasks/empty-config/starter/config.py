"""Tiny key=value config parser with defaults."""

DEFAULTS = {
    "host": "localhost",
    "port": "8080",
    "debug": "false",
}


def parse_config(text):
    """Parse ``key=value`` lines, falling back to DEFAULTS."""
    lines = text.strip().splitlines()
    # The first line may be a section header like [server]; skip it.
    if lines[0].startswith("["):
        lines = lines[1:]

    config = dict(DEFAULTS)
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, _, value = line.partition("=")
        config[key.strip()] = value.strip()
    return config
