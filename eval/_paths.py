"""Sinov skriptlari uchun yo'llar. Ishlatish:
    import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); from _paths import *
"""
import os, pathlib

ROOT = os.environ.get("SAROB_ROOT") or str(pathlib.Path(__file__).resolve().parents[1])
VAR = os.environ.get("SAROB_VAR") or f"{ROOT}/var"
PROMPT = f"{ROOT}/apps/webui/prompts/sarob.md"
TOOLS_DIR = f"{ROOT}/apps/webui/tools"
FILTERS_DIR = f"{ROOT}/apps/webui/filters"
WORKSPACE = f"{VAR}/data/workspace"
BAZALAR = f"{VAR}/data/bazalar"
EVAL_OUT = f"{VAR}/eval_out"

__all__ = ["ROOT", "VAR", "PROMPT", "TOOLS_DIR", "FILTERS_DIR", "WORKSPACE", "BAZALAR", "EVAL_OUT"]
