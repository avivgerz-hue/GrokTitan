"""Settings for shipper: defaults, config file, environment, command line."""
import json

DEFAULTS = {"retries": 3, "timeout": 30.0}


class ConfigError(ValueError):
    pass


def _parse_args(args):
    out = {}
    i = 0
    while i < len(args):
        if args[i] in ("--retries", "--timeout") and i + 1 < len(args):
            out[args[i][2:]] = args[i + 1]
            i += 2
        else:
            raise ConfigError(f"unknown argument {args[i]!r}")
    return out


def load(args, env, config_file=None):
    cfg = DEFAULTS
    cli = _parse_args(args)
    if env.get("SHIPPER_RETRIES"):
        cfg["retries"] = env["SHIPPER_RETRIES"]
    if env.get("SHIPPER_TIMEOUT"):
        cfg["timeout"] = env["SHIPPER_TIMEOUT"]
    if config_file:
        with open(config_file, encoding="utf-8") as fh:
            cfg.update(json.load(fh))
    if cli.get("retries"):
        cfg["retries"] = int(cli["retries"])
    if cli.get("timeout"):
        cfg["timeout"] = float(cli["timeout"])
    return cfg
