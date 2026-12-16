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
            out[args[i][2:]] = (args[i + 1], "--" + args[i][2:])
            i += 2
        else:
            raise ConfigError(f"unknown argument {args[i]!r}")
    return out


def _coerce(name, value, source):
    try:
        if name == "retries":
            if isinstance(value, bool) or (isinstance(value, float) and value != int(value)):
                raise ValueError
            number = int(value)
            if number < 0:
                raise ValueError
            return number
        number = float(value)
        if isinstance(value, bool) or not number > 0 or number == float("inf"):
            raise ValueError
        return number
    except (TypeError, ValueError):
        raise ConfigError(f"invalid {name} {value!r} from {source}") from None


def load(args, env, config_file=None):
    layers = []  # lowest priority first: (name, value, source)
    for name, value in DEFAULTS.items():
        layers.append((name, value, "default"))
    if config_file:
        with open(config_file, encoding="utf-8") as fh:
            data = json.load(fh)
        for name in DEFAULTS:
            if name in data:
                layers.append((name, data[name], f"config file key {name}"))
    for name, var in (("retries", "SHIPPER_RETRIES"), ("timeout", "SHIPPER_TIMEOUT")):
        if var in env and env[var] != "":
            layers.append((name, env[var], var))
    for name, (value, flag) in _parse_args(args).items():
        layers.append((name, value, flag))
    cfg = {}
    for name, value, source in layers:
        cfg[name] = _coerce(name, value, source)
    return cfg
