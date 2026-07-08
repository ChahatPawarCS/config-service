import os
from typing import List

import yaml
from dotenv import dotenv_values
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

DEFAULTS = {
    "port": 8000,
    "workers": 1,
    "debug": False,
    "log_level": "info",
    "api_key": "default-secret-000",
}


def to_bool(value):
    return str(value).strip().lower() in (
        "true",
        "1",
        "yes",
        "on",
    )


@app.get("/effective-config")
def effective_config(set: List[str] = Query(default=[])):
    config = DEFAULTS.copy()

    # -----------------------
    # YAML Layer
    # -----------------------
    env_name = "development"
    yaml_file = f"config.{env_name}.yaml"

    if os.path.exists(yaml_file):
        with open(yaml_file, "r") as f:
            yaml_config = yaml.safe_load(f) or {}
            config.update(yaml_config)

    # -----------------------
    # .env Layer
    # -----------------------
    env_values = dotenv_values(".env")

    if "APP_PORT" in env_values:
        config["port"] = int(env_values["APP_PORT"])

    if "NUM_WORKERS" in env_values:
        config["workers"] = int(env_values["NUM_WORKERS"])

    if "APP_DEBUG" in env_values:
        config["debug"] = to_bool(env_values["APP_DEBUG"])

    if "APP_LOG_LEVEL" in env_values:
        config["log_level"] = env_values["APP_LOG_LEVEL"]

    if "APP_API_KEY" in env_values:
        config["api_key"] = env_values["APP_API_KEY"]

    # -----------------------
    # OS Environment Layer
    # -----------------------
    mapping = {
        "APP_PORT": "port",
        "APP_WORKERS": "workers",
        "APP_DEBUG": "debug",
        "APP_LOG_LEVEL": "log_level",
        "APP_API_KEY": "api_key",
    }

    for env_key, cfg_key in mapping.items():
        if env_key in os.environ:
            value = os.environ[env_key]

            if cfg_key in ("port", "workers"):
                value = int(value)
            elif cfg_key == "debug":
                value = to_bool(value)

            config[cfg_key] = value

    # -----------------------
    # CLI Overrides
    # -----------------------
    for item in set:
        if "=" not in item:
            continue

        key, value = item.split("=", 1)

        if key in ("port", "workers"):
            config[key] = int(value)
        elif key == "debug":
            config[key] = to_bool(value)
        else:
            config[key] = value

    # Mask secret
    config["api_key"] = "****"

    return config