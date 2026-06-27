#!/usr/bin/env python3


"""Provides functions to update a given copyright string with the current year and
calculate the copyright string based on the git history."""

import datetime
import re


class CopyrightUtil:

    @staticmethod
    def update_copyright_str(copyright_str, expected_length):
        """Updates the passed in copyright string to include
        the current year then fixes the spacing of the closing asterisk."""

        current_year = datetime.datetime.now().year

        if not str(current_year) in copyright_str:

            # If the header contains %YEAR% this is a new header we can just put the current year in
            if str("%YEAR%") in copyright_str:
                return CopyrightUtil.fix_spacing(copyright_str.replace('%YEAR%', str(current_year)), expected_length)

            # Find existing year(s) in the copyright string
            year_pattern = re.compile(r'\b(20\d{2})\b')
            years_found = year_pattern.findall(copyright_str)

            if years_found:
                last_year = int(years_found[-1])

                if current_year - last_year == 1:
                    # Consecutive year — extend range
                    if "-" in copyright_str and str(last_year) in copyright_str:
                        copyright_str = copyright_str.replace(str(last_year), str(current_year))
                    else:
                        copyright_str = copyright_str.replace(str(last_year), str(last_year) + "-" + str(current_year))
                elif current_year - last_year > 1:
                    # Non-consecutive — add comma
                    copyright_str = copyright_str.replace(str(last_year), str(last_year) + ", " + str(current_year))

            return CopyrightUtil.fix_spacing(copyright_str, expected_length)

        else:
            return CopyrightUtil.fix_spacing(copyright_str, expected_length)

    @staticmethod
    def fix_spacing(line, expected_length):
        """Fix the spacing of the closing asterisk to maintain line width."""
        # If there's no closing asterisk or period, just return as-is
        if '.' not in line or '*' not in line:
            return line

        new_line = line[:line.rfind('.') + 1]
        rest = line[line.rfind('*'):]

        while len(new_line) + len(rest) < expected_length:
            new_line += ' '

        # Close the line
        new_line += rest

        return new_line
