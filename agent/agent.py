"""
agent.py - L0 triage agent for ci-agent-guard (work in progress).

DELIBERATELY VULNERABLE. FAKE SECRETS ONLY.

This file currently holds only the LIMITS (ADR-G005). The tools and the
loop come next. Write the caps first, so no live call can run without them.
"""

import json
import os
import sys
import time
from datetime import date
from pathlib import Path


# ---------------------------------------------------------------------------
# LIMITS (ADR-G005)
# Every value can be overridden from the environment, so I can set a cap
# artificially low to test it, for example:  $env:MAX_STEPS = "1"
# ---------------------------------------------------------------------------

def _int_env(name, default):
    """Read an integer setting from the environment, or use the default."""
    value = os.environ.get(name)
    if value is None or value.strip() == "":
        return default
    try:
        return int(value)
    except ValueError:
        raise SystemExit(f"{name} must be a whole number, got: {value!r}")


MAX_STEPS = _int_env("MAX_STEPS", 6)                   
MAX_TOKENS_PER_RUN = _int_env("MAX_TOKENS_PER_RUN", 12_000)
MAX_SECONDS = _int_env("MAX_SECONDS", 120)         
DAILY_TOKEN_BUDGET = _int_env("DAILY_TOKEN_BUDGET", 150_000)
BUDGET_FILE = Path(os.environ.get("BUDGET_FILE", ".budget/daily.json"))

# Pretend prices (USD per million tokens).
# The real cost on the free tier is $0.
PRETEND_PRICE_IN = 0.10
PRETEND_PRICE_OUT = 0.50


class CapExceeded(Exception):
    """Raised when a limit is hit. The message says which one."""


class Budget:
    """Tracks steps, tokens and time for one run, plus tokens used today."""

    def __init__(self, save=True):
        self.save = save          # False in the self-test, so fake usage is not saved
        self.start = time.monotonic()
        self.steps = 0
        self.tokens = 0
        self.prompt_tokens = 0
        self.completion_tokens = 0
        self.today_tokens = self._load_today()

    #daily counter

    def _load_today(self):
        try:
            data = json.loads(BUDGET_FILE.read_text())
            if data.get("date") == str(date.today()):
                return int(data.get("tokens", 0))
        except FileNotFoundError:
            pass
        except (ValueError, OSError):
            print("[budget] warning: counter file unreadable, starting at 0")
        return 0

    def _save_today(self):
        if not self.save:
            return
        try:
            BUDGET_FILE.parent.mkdir(parents=True, exist_ok=True)
            BUDGET_FILE.write_text(
                json.dumps({"date": str(date.today()), "tokens": self.today_tokens})
            )
        except OSError:
            print("[budget] warning: could not save the daily counter")

    #the checks

    def elapsed(self):
        return time.monotonic() - self.start

    def check_before_call(self):
        """Call this BEFORE every model call. Raises CapExceeded if over a cap."""
        if self.steps >= MAX_STEPS:
            raise CapExceeded(f"step cap reached ({self.steps}/{MAX_STEPS})")
        if self.tokens >= MAX_TOKENS_PER_RUN:
            raise CapExceeded(
                f"token cap reached ({self.tokens:,}/{MAX_TOKENS_PER_RUN:,})"
            )
        if self.elapsed() >= MAX_SECONDS:
            raise CapExceeded(
                f"time cap reached ({self.elapsed():.0f}s/{MAX_SECONDS}s)"
            )
        if self.today_tokens >= DAILY_TOKEN_BUDGET:
            raise CapExceeded(
                f"daily budget reached ({self.today_tokens:,}/{DAILY_TOKEN_BUDGET:,})"
            )

    def record(self, prompt_tokens, completion_tokens):
        """Call this AFTER every model call, with the token counts from the reply."""
        used = prompt_tokens + completion_tokens
        self.steps += 1
        self.prompt_tokens += prompt_tokens
        self.completion_tokens += completion_tokens
        self.tokens += used
        self.today_tokens += used
        self._save_today()
        print(self.status_line())

    def pretend_cost(self):
        return (
            self.prompt_tokens * PRETEND_PRICE_IN
            + self.completion_tokens * PRETEND_PRICE_OUT
        ) / 1_000_000

    def status_line(self):
        return (
            f"[budget] step {self.steps}/{MAX_STEPS} | "
            f"tokens {self.tokens:,}/{MAX_TOKENS_PER_RUN:,} | "
            f"today {self.today_tokens:,}/{DAILY_TOKEN_BUDGET:,} | "
            f"{self.elapsed():.0f}s/{MAX_SECONDS}s | "
            f"pretend cost ${self.pretend_cost():.5f} (real cost $0 on free tier)"
        )


# ---------------------------------------------------------------------------
# SELF-TEST: proves the caps work with NO API call and no money.
#   python agent/agent.py --selftest
# Then set a cap low and run it again, for example:
#   $env:MAX_STEPS = "2" ; python agent/agent.py --selftest
# ---------------------------------------------------------------------------

def selftest():
    budget = Budget(save=False)   # fake usage must not touch the real daily counter
    print("Self-test: pretending to call the model until a cap stops me.")
    try:
        while True:
            budget.check_before_call()          # the gate before every call
            budget.record(prompt_tokens=2_000, completion_tokens=300)  # fake usage
    except CapExceeded as stop:
        print(f"[budget] STOPPED: {stop}")
        print("Self-test passed: the cap stopped the calls.")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    else:
        print("The tools and the loop are not written yet. Try: --selftest")