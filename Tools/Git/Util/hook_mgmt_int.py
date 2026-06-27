#!/usr/bin/env python3


"""
Defines an interface to use with the Hook Manager.

The execute method will execute the individual hook that was registered.
"""


class HookInterface:
    """Interface to execute hooks."""

    def execute(self):
        """Execute the hook."""
        raise NotImplementedError("Execute method was not defined.")
