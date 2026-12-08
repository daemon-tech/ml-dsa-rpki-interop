#!/usr/bin/env python3
import os
import sys
port = 28874
args = []
for arg in sys.argv[1:]:
    arg = arg.replace('rsync://example.invalid:8873/', f'rsync://127.0.0.1:{port}/')
    arg = arg.replace('rsync://example.invalid/', f'rsync://127.0.0.1:{port}/')
    args.append(arg)
os.execv('/usr/bin/rsync', ['rsync', *args])
