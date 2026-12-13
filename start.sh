#!/bin/bash
# Start the Linux lab: challenges page plus a built-in Ubuntu terminal.
# Options: --local (use this Mac's shell), --port N, --no-open, --reset-home
cd "$(dirname "$0")" && exec python3 server.py "$@"
