#!/usr/bin/env python3


# Add specified header comments to targeted files (license/copyright headers).

# (run: python2.7 tools/add-header.py -f [header file path] [list of file paths or directory paths])

import argparse
import codecs
import copy
import datetime
import fileinput
import json
import itertools
import os
import io
import re
import sys
from Headers.copyright import CopyrightUtil
from Util.hook_util import apply_to_changed_files

PATH = os.path.join(os.path.dirname(os.path.realpath(__file__)), "settings.json")

# Some Variables that are common to various functions.
# Open-Header and Close-Header Tag definitions as strings
open_header = ""
close_header = ""

open_tag = "<BEGIN"
close_tag = "<END"

# The comment dictionary definition that maps file extensions (.cpp, .py, etc.) to the
# corresponding comment block for that type with an insert tag for the format command.
# This set of files should be reproduced in the settings.json, under exclude_patterns
# for those marked None (ignored) and include_patterns for all others.
comment = {
    r".+\.bat$":                 "@REM {0}",
    r".+\.c$":                   "// {0}",
    r".+\.cpp$":                 "// {0}",
    r".+\.tpp$":                 "// {0}",
    r".+\.hpp$":                 "// {0}",
    r".+\.h$":                   "// {0}",
    r".+\.cs$":                  "// {0}",
    r".+\.gradle$":              "// {0}",
    r".+\.groovy$":              "// {0}",
    r".+\.sh$":                  "# {0}",
    r".+\.py$":                  "# {0}",
    r".+\.pyw$":                 "# {0}",
    r".+\.ps1$":                 "# {0}",
    r".+\.makefile$":            "# {0}",
    r"(.+/)*Makefile(\..+)?":    "# {0}",
    r"(.+/)*CMakeLists\.txt":    "# {0}",
    r".+/Verification/.+\.tcf$": "$ {0}",
    r".+\.xml$":                 "<!-- {0} -->",
    r"(.+/)*build\.config$":     "<!-- {0} -->",
    r".+\.m$":                   "% {0}",
    r".+\.cfg$":                 None,
    r".+\.json$":                None,
    r".+\.dia$":                 None,
    r".+\.odt$":                 None,
    r".+\.sln$":                 None,
    r".+\.vcproj$":              None,
    r".+\.gif$":                 None,
    r".+\.def$":                 None,
}

# Initializing the dictionary that will hold the specified header with comments for different file types.
headers = {}


# A function for determining the file type of a specified file.
def check_file_type(filename):
    """Checks if the given file name matches a pattern in the 'comment' dictionary.
    The first matching pattern is returned. If no pattern matches, None is returned.
    """
    for file_type in comment:
        if re.fullmatch(file_type, filename):
            return file_type
    return None


# A function that reads a text file contating the header to be added and adds the appropriate
# comment type to each line of the target file.
def add_comment(header, file_type):
    """Adds appropriate coments to each line of the header depending on file type."""
    # Open header file and each line into a list known as header_lines. Close when done.
    with open(header, 'r') as h:
        header_lines = h.readlines()

    # Read and Store the source headers open and close tags.
    global open_header, close_header
    open_header = header_lines[0]
    close_header = header_lines[-1]

    # Store the mapped string corresponding to the file extension for the target file.
    lines = []

    c = comment[file_type]
    if c:
        for l in header_lines:
            l = l.strip(os.linesep)
            lines.append(c.format(l) + "\n")

    # Returns a list where each element is a line of the header file with the appropriate comment tag,
    # as well as the the open and close header tags.
    return lines


# A function that adds the a specified header text to the begining of a target file with the
# appropriate comment tags.
def add_header(filename):
    """Adds 'header' to the begining of filename."""
    global headers

    # header_added determines if the selected file already has a the required header and if not,
    # tracks if the code has successfully added a header to the file.
    header_found = False
    header_added = False
    header_updated = False

    updated_file_content = io.StringIO()

    # Checks for the condition that the target file is supported for this operation.
    file_type = check_file_type(filename)
    if file_type and comment[file_type]:
        # Retrieving appropriately commented header from headers dictionary.
        header = copy.deepcopy(headers[file_type])

        # The Copyright line is more dynamic than the others. Calculate here
        # how long a header line should be, so that we can make sure the
        # Copyright line has the correct length after we update it.
        copyright_line_length = max([len(line) for line in header])

        # Storing appropriate comment value.
        comment_value = comment[file_type]

        # Calls fileinput that creates an iterable object 'file_lines'.
        # As inplace = True, the file is edited one line at a time.
        file_lines = fileinput.FileInput(filename)

        try:
            # Get the first line.
            line = next(file_lines)

            # If it starts with the UTF-8 BOM, then preserve the BOM.
            if line.startswith(codecs.BOM_UTF8.decode("utf-8")):
                updated_file_content.write(codecs.BOM_UTF8)
                line = line[len(codecs.BOM_UTF8):]

            # If it's a shebang line, then preserve the whole line.
            if line.startswith("#!"):
                updated_file_content.write(line)
                line = next(file_lines)

            # If it's an XML declartion, then preserve the whole line.
            if line.startswith("<?xml"):
                updated_file_content.write(line)
                line = next(file_lines)

            global open_tag, close_tag, open_header, close_header
            my_open_header = comment_value.format(open_header.strip())
            my_close_header = comment_value.format(close_header.strip())

            # If it's a .m file, handle as follows...
            if file_type == ".+\.m$":
                # Search until the end of the function definition including help comments
                if line.startswith("function"):
                    if "(" in line:
                        while ")" not in line:
                            updated_file_content.write(line)
                            line = next(file_lines)
                    updated_file_content.write(line)
                    line = next(file_lines)
                    nw_line = line.strip()
                    while nw_line.startswith("%") and open_tag not in line:
                        updated_file_content.write(line)
                        line = next(file_lines)
                        nw_line = line.strip()
                        
                # Search until the end of the class definition including help comments
                elif line.startswith("classdef"):
                    updated_file_content.write(line)
                    line = next(file_lines)
                    nw_line = line.strip()
                    while nw_line.startswith("%") and open_tag not in line:
                        updated_file_content.write(line)
                        line = next(file_lines)
                        nw_line = line.strip()
                        
                else: # Script file
                    # no operation
                    pass

                # Setup temporary artifacts to determine if markings are found elsewhere in the file
                # Temporary string for current line
                temp_line = copy.copy(line)

                # Temporary IO string
                temp_filecont = io.StringIO()
                temp_filecont.write(updated_file_content.getvalue())

                # Temporary iterable object based on location of the current iterable object
                line_num = file_lines.filelineno()
                temp_obj = fileinput.FileInput(filename)
                while temp_obj.filelineno() is not line_num:
                    next(temp_obj)

                # Determine if markings are anywhere in file
                while open_tag not in line:
                    try:
                        updated_file_content.write(line)
                        line = next(file_lines)
                    except Exception:
                        # Reset to previously set line and file contents
                        line = temp_line
                        file_lines = temp_obj
                        updated_file_content = temp_filecont
                        break

            # now see if the first line contains any header at all
            # find each header and deal with it
            while open_tag in line:

                # if this is the header we're looking for
                if line.startswith(my_open_header):
                    header_found = True

                    # build up the current header to determine if the one to add matches
                    current_header = []
                    # remove all lines of the header
                    while not line.startswith(my_close_header):
                        current_header.append(line)
                        line = next(file_lines)

                    # add the last line of the header
                    current_header.append(line)

                    # now we've read the last line of the header we're looking for.
                    # print out the header we want to update
                    # Iterate through the new header list and add each line to the original file.
                    # Update the copyright header if it does not contain the current year then fix spacing
                    copyright_index = 0
                    updated_copyright_line = None

                    for header_line in header:
                        if not 'Copyright' in header_line:
                            updated_file_content.write("{0}".format(header_line))
                        else:
                            copyright_index = header.index(header_line)
                            final_copyright_line_length = len(comment_value.format("")) + copyright_line_length

                            # Extra the previous copyright year(s) and insert into the template
                            regex = re.compile(r'((?P<year>\d{4})[\s\-,]*)+')
                            previous_year = regex.search(current_header[copyright_index]).group().strip()
                            current_header[copyright_index] = CopyrightUtil.fix_spacing(
                                header_line.replace('%YEAR%', previous_year),
                                copyright_line_length
                            )

                            if str(datetime.datetime.now().year) in current_header[copyright_index] and len(current_header[copyright_index]) == final_copyright_line_length:
                                current_header_line = current_header[copyright_index]
                                updated_file_content.write("{0}".format(current_header_line))
                            else:
                                try:
                                    updated_copyright_line = CopyrightUtil.update_copyright_str(
                                        current_header[copyright_index],
                                        copyright_line_length
                                    )
                                except Exception:
                                    # Not the format we were expecting so we'll just replace it with what the copyright
                                    # line should be in the new header.
                                    updated_copyright_line = CopyrightUtil.update_copyright_str(
                                        header[copyright_index],
                                        copyright_line_length
                                    )

                                updated_file_content.write("{0}".format(updated_copyright_line))

                    if updated_copyright_line:
                        header[copyright_index] = updated_copyright_line

                    if current_header != header:
                        header_updated = True

                    # now get the next line, which is either another header or the start of the file proper,
                    # and start the loop over to process any remaining headers
                    line = next(file_lines)
                    continue

                # write the header we're not looking for out as is
                while not close_tag in line:
                    updated_file_content.write(line)
                    line = next(file_lines)

                # print close tag
                updated_file_content.write(line)
                line = next(file_lines)

            # if we didn't find and replace the header, add it at the end.
            if not header_found:
                if file_type == ".+\.m$":
                    updated_file_content.write('\n')
                for header_line in header:
                    if not 'Copyright' in header_line:
                        updated_file_content.write("{0}".format(header_line))
                    else:
                        updated_file_content.write("{0}".format(
                            CopyrightUtil.update_copyright_str(header_line, copyright_line_length)
                        ))
                header_added = True

            # check to see if the line after the headers is a blank line.  if not, add one:
            if line.strip() != '':
                updated_file_content.write("\n")

            # write out the line after the headers
            updated_file_content.write(line)

            # finally, write out the rest of the file
            for line in file_lines:
                updated_file_content.write(line)

            file_lines.close()
        except StopIteration:
            # End of file reached while processing headers this is normal for
            # files that are entirely header or very short files.
            if file_lines:
                file_lines.close()

    if header_added or header_updated:
        with open(filename, 'w') as f:
            f.write(updated_file_content.getvalue())

    if header_added:
        print("Added header to {}".format(filename))
    elif header_updated:
        print("Updated header in {}".format(filename))
    elif file_type and not comment[file_type]:
        print("Ignoring: {}".format(filename))
    elif not file_type:
        print("File type not supported for: {}".format(filename))

    return header_added or header_updated


# Primary function of this module. It takes a header file and a list of files to modify
# and applies the addHeader function defined above.
def add_headers(header_file, files):
    """Files is a list of files and/or directories to search recursively."""
    global headers
    headers = dict((file_type, add_comment(header_file, file_type)) for file_type in comment)

    # Generates an iterable sequence of paths to files within a directory if the name specified is actually a directory
    filegen = (os.path.join(root, filename) for directory in files if os.path.exists(directory) and os.path.isdir(directory)

                                            # Walks through a specified directory and
                                            # creates a tuple with (root, sub_dir, files within sub_dir)
                                            for (root, dirs, filenames) in os.walk(directory)

                                            # Iterates through all files in tuple above.
                                            for filename in filenames)

    # Check if not a Directory and create list of Filenames from files specified.
    filenames = [f for f in files if os.path.exists(f) and not os.path.isdir(f)]
    # Iterates through the chained sequences, filenames and filegen and calls the add header function.
    # Use sum to flatten the list
    return [add_header(f) for f in itertools.chain(filenames, filegen)]


def run_over_all(header_file):
    with open(PATH) as fin:
        settings = json.load(fin)

    global headers
    headers = dict((file_type, add_comment(header_file, file_type)) for file_type in comment)

    apply_to_changed_files(add_header,
                           include_patterns=settings["include_patterns"],
                           exclude_patterns=settings["exclude_patterns"],
                           all_files=True)


# Main function of this script. Reads in parameters (header file, target file or directory).
if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    # Take the the first argument as the header filename.
    parser.add_argument('-f', '--header', action="store", required=True, help="Header .txt file")
    parser.add_argument('-a', '--all', action='store_true', help='Runs the header script over the entire codebase')

    # Take all other arguments into a list called files as an arbitrary set of filenames and directories.
    parser.add_argument('files', nargs='*', help="Target File")
    args = parser.parse_args()

    if not args.all:
        add_headers(args.header, args.files)
    else:
        run_over_all(args.header)
        print('Done!')
