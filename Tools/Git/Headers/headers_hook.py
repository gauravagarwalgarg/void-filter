#!/usr/bin/env python3


"""Module to provide file header updates."""

import json
import os
import sys
import itertools
from Util import hook_mgmt_int, hook_util
from Headers import add_header

PATH = os.path.join(os.path.dirname(os.path.realpath(__file__)), "settings.json")

# Loading common settings
with open(PATH) as fin:
    SETTINGS = json.load(fin)

MARKINGS_FILES = SETTINGS["markings_files"]
INCLUDE_PATTERNS = SETTINGS["include_patterns"]
EXCLUDE_PATTERNS = SETTINGS["exclude_patterns"]


class AddMarkingsHook(hook_mgmt_int.HookInterface):
    """Adds/updates the copyright header."""

    def execute(self):
        """Add markings to the file."""
        def add_markings_to_files(target_files):
            path = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__)))))
            result = [add_header.add_headers(os.path.join(path, m), target_files) for m in MARKINGS_FILES]
            # Flatten the list before returning
            return list(itertools.chain.from_iterable(result))

        print("Checking file headers...")
        sys.stdout.flush()
        result = hook_util.apply_to_changed_files(
            function=add_markings_to_files,
            include_patterns=INCLUDE_PATTERNS,
            exclude_patterns=EXCLUDE_PATTERNS
        )

        # Use sum to flatten the list and check if any files
        # were changed. If they were kick the user
        # back out (return false) so they can re-add the files
        result = True not in list(itertools.chain.from_iterable(result))

        if not result:
            print("Files headers have been modified. Please stage changes and re-commit.")

        return result
