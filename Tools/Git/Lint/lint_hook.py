#!/usr/bin/env python3
"""
lint_hook.py Multi-language lint and static analysis hook for pre-commit.

Supports: C/C++ (clang-format + cppcheck), Python (ruff or flake8),
Shell (shellcheck), YAML (yamllint), JSON/XML (syntax validation),
and secrets detection.

All configuration lives in settings.json alongside this file.
Repos using void-filter just set git core.hooksPath — no local config needed.
"""

import json
import os
import re
import subprocess
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), "..", "Util"))
import hook_util  # noqa: E402
import hook_mgmt_int  # noqa: E402

SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
SETTINGS_PATH = os.path.join(SCRIPT_DIR, "settings.json")
CONFIGS_DIR = os.path.join(SCRIPT_DIR, "configs")


def load_settings():
    """Load lint settings from settings.json."""
    with open(SETTINGS_PATH) as f:
        return json.load(f)


def tool_available(tool_name):
    """Check if a tool is available on PATH."""
    return hook_util.which(tool_name) is not None


def run_tool(command, files=None, capture=True):
    """
    Run a tool command. Returns (success, output).

    :param list command: Command and arguments
    :param list files: Files to append to command
    :param bool capture: Capture output
    :return: (success, output)
    :rtype: tuple
    """
    cmd = command + (files or [])
    try:
        result = subprocess.run(
            cmd, capture_output=capture, text=True, timeout=120
        )
        return result.returncode == 0, result.stdout + result.stderr
    except FileNotFoundError:
        return True, ""  # Tool not installed, skip gracefully
    except subprocess.TimeoutExpired:
        return False, "TIMEOUT: {} took too long".format(command[0])


# ─── C/C++ Checks ──────────────────────────────────────────────────────────────

def check_cpp_format(files, settings):
    """Run clang-format or astyle on C/C++ files."""
    cfg = settings["cpp"]
    filtered = hook_util.filter_files(
        files, cfg["include_patterns"], cfg["exclude_patterns"]
    )
    if not filtered:
        return True

    formatter = cfg.get("formatter", "clang-format")

    if formatter == "clang-format" and tool_available("clang-format"):
        success, output = run_tool(
            ["clang-format", "--dry-run", "--Werror", "--style=file"], filtered
        )
        if not success:
            print("  [FAIL] clang-format: Files need formatting")
            print("         Run: clang-format -i <files>")
            if output.strip():
                for line in output.strip().split("\n")[:5]:
                    print("         " + line)
            return False
        return True

    elif tool_available("astyle"):
        # Fallback to astyle (existing behavior)
        from Style import style_hook
        return style_hook.enforce_astyle_on(filtered)

    print("  [SKIP] No C/C++ formatter found (install clang-format or astyle)")
    return True


def check_cpp_static(files, settings):
    """Run cppcheck on C/C++ files."""
    cfg = settings["cpp"]
    filtered = hook_util.filter_files(
        files, cfg["include_patterns"], cfg["exclude_patterns"]
    )
    if not filtered:
        return True

    if not tool_available("cppcheck"):
        return True  # Skip if not installed

    args = cfg.get("cppcheck_args", ["--enable=warning", "--error-exitcode=1", "--quiet", "--language=c++"])
    success, output = run_tool(["cppcheck"] + args, filtered)

    if not success:
        print("  [FAIL] cppcheck found issues:")
        for line in output.strip().split("\n")[:10]:
            if line.strip():
                print("         " + line)
        return False
    return True


# ─── Python Checks ─────────────────────────────────────────────────────────────

def check_python(files, settings):
    """Run ruff (preferred) or flake8 on Python files."""
    cfg = settings["python"]
    filtered = hook_util.filter_files(
        files, cfg["include_patterns"], cfg["exclude_patterns"]
    )
    if not filtered:
        return True

    linter = cfg.get("linter", "ruff")
    success = True

    if linter == "ruff" and tool_available("ruff"):
        # Ruff lint check
        ruff_config = os.path.join(CONFIGS_DIR, "ruff.toml")
        lint_args = cfg.get("ruff_args", ["check", "--quiet"])
        cmd = ["ruff"] + lint_args + ["--config", ruff_config]
        lint_ok, output = run_tool(cmd, filtered)
        if not lint_ok:
            print("  [FAIL] ruff lint:")
            for line in output.strip().split("\n")[:15]:
                if line.strip():
                    print("         " + line)
            success = False

        # Ruff format check (warning only doesn't block commit)
        fmt_args = cfg.get("ruff_format_args", ["format", "--check", "--quiet"])
        cmd = ["ruff"] + fmt_args + ["--config", ruff_config]
        fmt_ok, output = run_tool(cmd, filtered)
        if not fmt_ok:
            print("  [WARN] ruff format: Files need formatting")
            print("         Run: ruff format <files>")
            # Don't block commit for formatting CI will catch it
            # success = False

    elif tool_available("flake8"):
        # Fallback to flake8
        flake8_args = cfg.get("flake8_args", ["--max-line-length=132"])
        lint_ok, output = run_tool(["flake8"] + flake8_args, filtered)
        if not lint_ok:
            print("  [FAIL] flake8:")
            for line in output.strip().split("\n")[:15]:
                if line.strip():
                    print("         " + line)
            success = False
    else:
        print("  [SKIP] No Python linter found (install ruff or flake8)")

    return success


# ─── Shell Checks ──────────────────────────────────────────────────────────────

def check_shell(files, settings):
    """Run shellcheck on shell scripts."""
    cfg = settings["shell"]
    filtered = hook_util.filter_files(
        files, cfg["include_patterns"], cfg["exclude_patterns"]
    )
    if not filtered:
        return True

    if not tool_available("shellcheck"):
        return True  # Skip if not installed

    args = cfg.get("shellcheck_args", ["--severity=warning", "--shell=bash", "--format=gcc"])
    success, output = run_tool(["shellcheck"] + args, filtered)

    if not success:
        print("  [WARN] shellcheck:")
        for line in output.strip().split("\n")[:10]:
            if line.strip():
                print("         " + line)
        # Warning only shell issues don't block commit
    return True


# ─── YAML Checks ──────────────────────────────────────────────────────────────

def check_yaml(files, settings):
    """Run yamllint on YAML files."""
    cfg = settings["yaml"]
    filtered = hook_util.filter_files(
        files, cfg["include_patterns"], cfg["exclude_patterns"]
    )
    if not filtered:
        return True

    if not tool_available("yamllint"):
        return True

    config_file = os.path.join(CONFIGS_DIR, "yamllint.yml")
    success, output = run_tool(
        ["yamllint", "-c", config_file, "--format", "parsable"], filtered
    )

    if not success:
        print("  [WARN] yamllint:")
        for line in output.strip().split("\n")[:10]:
            if line.strip():
                print("         " + line)
        # Warning only YAML style issues don't block commit
    return True


# ─── JSON/XML Syntax Validation ────────────────────────────────────────────────

def check_json(files, settings):
    """Validate JSON syntax."""
    cfg = settings["json"]
    filtered = hook_util.filter_files(
        files, cfg["include_patterns"], cfg["exclude_patterns"]
    )
    if not filtered:
        return True

    import json as json_mod
    success = True
    for f in filtered:
        if not os.path.isfile(f):
            continue
        try:
            with open(f) as fh:
                json_mod.load(fh)
        except (json_mod.JSONDecodeError, UnicodeDecodeError) as e:
            print("  [FAIL] Invalid JSON: {} {}".format(f, e))
            success = False
    return success


def check_xml(files, settings):
    """Validate XML syntax."""
    cfg = settings["xml"]
    filtered = hook_util.filter_files(
        files, cfg["include_patterns"], cfg["exclude_patterns"]
    )
    if not filtered:
        return True

    import xml.etree.ElementTree as ET
    success = True
    for f in filtered:
        if not os.path.isfile(f):
            continue
        try:
            ET.parse(f)
        except ET.ParseError as e:
            print("  [FAIL] Invalid XML: {} {}".format(f, e))
            success = False
    return success


# ─── BitBake/Yocto Checks ─────────────────────────────────────────────────────

def check_bitbake(files, settings):
    """Lint BitBake/Yocto recipe files (.bb, .bbappend, .bbclass, .inc, .conf)."""
    cfg = settings.get("bitbake", {})
    if not cfg:
        return True

    filtered = hook_util.filter_files(
        files, cfg.get("include_patterns", []), cfg.get("exclude_patterns", [])
    )
    if not filtered:
        return True

    checks = cfg.get("checks", {})
    success = True

    # Try oelint-adv first (the proper BitBake linter)
    if tool_available("oelint-adv"):
        args = cfg.get("oelint_args", [])
        lint_ok, output = run_tool(["oelint-adv"] + args, filtered)
        if not lint_ok:
            print("  [FAIL] oelint-adv (BitBake linter):")
            for line in output.strip().split("\n")[:15]:
                if line.strip():
                    print("         " + line)
            success = False
        return success

    # Fallback: built-in checks when oelint-adv is not installed
    deprecated_vars = checks.get("deprecated_vars", [])
    max_line = checks.get("line_length", 200)

    for f in filtered:
        if not os.path.isfile(f):
            continue
        try:
            with open(f, errors='ignore') as fh:
                lines = fh.readlines()
        except (IOError, OSError):
            continue

        file_issues = []

        for line_num, line in enumerate(lines, 1):
            # Trailing whitespace
            if checks.get("trailing_whitespace", True) and line.rstrip('\n') != line.rstrip():
                file_issues.append("{}:{}: trailing whitespace".format(f, line_num))

            # Tab characters (BitBake convention is spaces)
            if checks.get("tabs", True) and '\t' in line and not f.endswith('.conf'):
                file_issues.append("{}:{}: tab character (use spaces)".format(f, line_num))

            # Line length
            if len(line.rstrip('\n')) > max_line:
                file_issues.append("{}:{}: line too long ({} > {})".format(
                    f, line_num, len(line.rstrip('\n')), max_line))

            # Deprecated variable syntax (Yocto 4.0+ uses : instead of _)
            for dep_var in deprecated_vars:
                if dep_var in line and not line.strip().startswith('#'):
                    new_var = dep_var.replace('_${PN}', ':${PN}')
                    file_issues.append("{}:{}: deprecated '{}' use '{}' (override syntax)".format(
                        f, line_num, dep_var, new_var))

        # Check for LICENSE variable in .bb files
        if checks.get("license_var", True) and f.endswith('.bb'):
            content = ''.join(lines)
            if 'LICENSE' not in content:
                file_issues.append("{}: missing LICENSE variable".format(f))

        # Check SRC_URI has integrity (md5sum/sha256sum)
        if checks.get("src_uri_integrity", True) and (f.endswith('.bb') or f.endswith('.bbappend')):
            content = ''.join(lines)
            if 'SRC_URI' in content and 'http' in content:
                if 'md5sum' not in content and 'sha256sum' not in content and 'SRC_URI[' not in content:
                    file_issues.append("{}: SRC_URI with http but no checksum (SRC_URI[md5sum]/[sha256sum])".format(f))

        if file_issues:
            success = False
            print("  [FAIL] BitBake issues in {}:".format(os.path.basename(f)))
            for issue in file_issues[:10]:
                print("         " + issue)

    if not success:
        print("         Install oelint-adv for comprehensive BitBake linting: pip install oelint-adv")

    return success


# ─── Secrets Detection ─────────────────────────────────────────────────────────

def check_secrets(files, settings):
    """Scan for accidentally committed secrets/credentials."""
    cfg = settings.get("secrets", {})
    if not cfg.get("enabled", False):
        return True

    patterns = [re.compile(p) for p in cfg.get("patterns", [])]
    exclude = cfg.get("exclude_patterns", [])

    if not patterns:
        return True

    # Filter out excluded files
    check_files = [f for f in files
                   if os.path.isfile(f) and
                   not any(re.search(ep, f) for ep in exclude)]

    success = True
    for f in check_files:
        try:
            with open(f, errors='ignore') as fh:
                for line_num, line in enumerate(fh, 1):
                    for pattern in patterns:
                        if pattern.search(line):
                            print("  [FAIL] Possible secret in {}:{} matches pattern".format(f, line_num))
                            success = False
                            break
                    if not success:
                        break
        except (IOError, OSError):
            continue

    if not success:
        print("         If this is a false positive, add the file to secrets.exclude_patterns in settings.json")
    return success


# ─── Hook Interface ────────────────────────────────────────────────────────────

class LintHook(hook_mgmt_int.HookInterface):
    """Multi-language lint hook for pre-commit."""

    def execute(self):
        """Execute all lint checks on staged files."""
        print("Running Multi-Language Lint Checks...")
        sys.stdout.flush()

        settings = load_settings()
        files = hook_util.get_changed_files()
        files = [f for f in files if f.strip()]  # Remove empty strings

        if not files:
            print("  No files to check.")
            return True

        success = True
        checks = [
            ("C/C++ Format", check_cpp_format),
            ("C/C++ Static Analysis", check_cpp_static),
            ("Python", check_python),
            ("Shell", check_shell),
            ("YAML", check_yaml),
            ("JSON", check_json),
            ("XML", check_xml),
            ("BitBake/Yocto", check_bitbake),
            ("Secrets", check_secrets),
        ]

        for name, check_fn in checks:
            result = check_fn(files, settings)
            if not result:
                success = False
            else:
                # Only print pass for checks that had files to process
                pass

        if success:
            print("  All lint checks passed.")
        else:
            print("\n  Fix the issues above and re-stage your changes.")

        return success


# Allow standalone execution for testing
if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Multi-language lint hook")
    parser.add_argument('-a', '--all', action='store_true', help='Run on all tracked files')
    parser.add_argument('files', nargs='*', help='Specific files to check')
    args = parser.parse_args()

    settings = load_settings()

    if args.all:
        files = hook_util.get_changed_files(None)
    elif args.files:
        files = args.files
    else:
        files = hook_util.get_changed_files()

    files = [f for f in files if f.strip()]
    success = True
    for name, fn in [("C/C++ Format", check_cpp_format), ("C/C++ Static", check_cpp_static),
                     ("Python", check_python), ("Shell", check_shell),
                     ("YAML", check_yaml), ("JSON", check_json),
                     ("XML", check_xml), ("BitBake", check_bitbake),
                     ("Secrets", check_secrets)]:
        if not fn(files, settings):
            success = False

    sys.exit(0 if success else 1)
