"""Prompter: turn a rough idea into a copy-ready prompt for the right AI tool."""

from .builder import BuildResult, build_prompt, detect_tool
from .profiles import PROFILES, get_profile

__all__ = ["BuildResult", "build_prompt", "detect_tool", "PROFILES", "get_profile"]
__version__ = "0.1.0"
