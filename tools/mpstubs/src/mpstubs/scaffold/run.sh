#!/bin/sh
# run the main.py script on the device using mpremote
set -eu
exec mpremote mount src run src/main.py