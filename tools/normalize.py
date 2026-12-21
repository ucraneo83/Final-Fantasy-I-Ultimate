"""One-time change: make the 2010s disassembly assemble with today's ca65.

ca65 no longer accepts a negative value (or ~x) where a byte is wanted:
`LDA #-1` becomes `LDA #<-1`, `.BYTE -4` becomes `.BYTE <-4`.
Only the lines given (file:line, from the assembler's errors) are touched.

Usage: ca65 ... 2>&1 | python3 -I tools/normalize.py <srcdir>
"""
import collections
import os
import re
import sys


def main():
    todo = collections.defaultdict(set)
    for line in sys.stdin:
        m = re.match(r"(\S+)\((\d+)\): Error: Range error", line)
        if m:
            todo[os.path.basename(m.group(1))].add(int(m.group(2)))
    for name, lines in todo.items():
        path = os.path.join(sys.argv[1], name)
        src = open(path).read().split("\n")
        for n in sorted(lines):
            code, sep, comment = src[n - 1].partition(";")
            new = re.sub(r"#\s*(?=[-~(])", "#<", code)
            if re.search(r"\.byte", code, re.I):
                new = re.sub(r"([\s,])(-\d+|-\$[0-9A-Fa-f]+)", r"\1<\2", code)
            if new == code:
                print("NOT CHANGED", name, n, code)
            src[n - 1] = new + sep + comment
            print(f"{name}:{n}: {code.strip()}  ->  {new.strip()}")
        open(path, "w").write("\n".join(src))


main()
