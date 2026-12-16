"""Command line entry point for shipper."""
import sys

import config


def main(args, env):
    try:
        cfg = config.load(args, env)
    except config.ConfigError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"retries={cfg['retries']} timeout={cfg['timeout']}")
    return 0


if __name__ == "__main__":
    import os
    sys.exit(main(sys.argv[1:], os.environ))
