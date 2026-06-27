#!/usr/bin/env python3


"""
Defines a utility to execute hooks and allow inheritance of hooks across repositories.

Hooks that implement the HookInterface need to be registered with the respective HookManager.
The hook managers align with the git hook events (e.g. PreCommitHookManager, CommitMsgHookManager).
"""

import os
import sys
from Headers import headers_hook
from Lint import lint_hook


class HookManager:
    """Base class for Hook Managers."""

    def __init__(self, hook_name):
        """Create a hook manager (with required hooks) to allow registering more hooks."""
        self._hooks = []
        self._hook_name = hook_name

    def register(self, hook):
        """
        Register a hook with the manager.

        :param hook_mgmt_int.HookInterface hook: The Hook object that implements the HookInterface.
        """
        self._hooks.append(hook)

    def execute_hooks(self):
        """
        Execute the hooks registered.

        :raise SystemExit: Exit with code 1 when hooks are unable to complete.
        """
        success = True

        separator = "===================="

        print("Running {} hook...".format(self._hook_name))
        print(separator)
        sys.stdout.flush()

        for hook in self._hooks:
            success = hook.execute() and success
            print(separator)

        if not success:
            sys.exit(">>>>> FAIL: The hook is unable to complete without user intervention. Please see messages above.")


class PreCommitHookManager(HookManager):
    """Pre-commit hook manager."""

    def __init__(self):
        """Create a hook manager for the pre-commit hook."""
        super().__init__("pre-commit")

        # Register required hooks
        self.register(headers_hook.AddMarkingsHook())
        self.register(lint_hook.LintHook())


class CommitMsgHookManager(HookManager):
    """Commit-msg hook manager."""

    def __init__(self, message_file):
        """
        Create a hook manager for the commit-msg hook.

        :Param str message_file: The path to the temporary git message file.
        """
        self.message_file = message_file
        super().__init__("commit-msg")
        # Commit message validation is now handled by hooks/commit-msg (bash)
