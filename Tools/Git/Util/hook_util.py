#!/usr/bin/env python3


import os
import re
import subprocess

def get_changed_files(against='HEAD'):
    """Return a list of files committed or staged since the given commit. If
    None specified, get a list of all files controlled in the git repo.
    """
    if not against:
        against = subprocess.check_output("git hash-object -t tree {}".format(os.devnull), shell=True).decode("utf-8").split('\n')[0]

    return subprocess.check_output("git diff --ignore-submodules --cached --name-only --diff-filter=AM -M100% {0}".format(against), shell=True).decode("utf-8").split('\n')

def filter_files(files, include_patterns=[], exclude_patterns=[]):
    """Filters the given list of strings, returning a list containing all strings
    containing at least one include pattern and no exclude patterns.
    """
    return [f for f in files
            if (not include_patterns or     [p for p in include_patterns if re.search(p, f)]) and \
               (not exclude_patterns or not [p for p in exclude_patterns if re.search(p, f)])]

def apply_to_changed_files(function, include_patterns=[], exclude_patterns=[], all_files=False):
    """Apply the given function to the files that match at least one
    include_pattern, do not match any exclude_patterns, and git has detected to
    have changed since the latest commit. If all_files is True, then it is run
    against all files checked into the repo instead instead of only files git
    has detected as changed.
    """
    against = None
    if not all_files:
        try:
            # Diff against HEAD. (Could also be empty!)
            subprocess.check_output('git rev-parse --verify HEAD', shell=True)
            against = 'HEAD'
        except subprocess.CalledProcessError:
            pass

    submodules = []
#    for sub_info in subprocess.check_output('git submodule', shell=True).decode('utf-8').rstrip('\n').split('\n'):
#        sub_info_split = sub_info.strip().split(' ')
#        if len(sub_info_split) != 3: continue
#        sub_hash, sub_name, sub_ref = sub_info_split
#        submodules.append(sub_name)

    files = get_changed_files(against)
    files = (f for f in files if f not in submodules)
    files = filter_files(files,
                         include_patterns=include_patterns,
                         exclude_patterns=exclude_patterns)

    return list(map(function, [files]))

def which(exe):
    """Given the name of an executable, return the path of the executable that
    would be called according to the PATH environment variable. You can omit
    the .exe file extension on Windows. It will append .exe to the file name and
    check for that too if the initial search fails.
    """
    for dir in os.getenv('PATH').split(os.path.pathsep):
        exe_path = os.path.join(dir, exe)
        if os.path.exists(exe_path) and os.access(exe_path, os.X_OK):
            return exe_path
    if os.name == 'nt' and not exe.endswith('.exe'):
        return which(exe + '.exe')
    return None

def is_merging():
    """Returns True if the git repository is in the middle of a merge.
    """
    return (subprocess.call("git rev-parse -q --verify MERGE_HEAD", shell=True) == 0)

def get_repo_dir():
    """Returns the path to the repository's head.
    """
    path = subprocess.getoutput("git rev-parse --show-toplevel")
    return path
