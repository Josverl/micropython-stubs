#!/bin/sh
# run the main.py script on the device using mpremote
set -eu
exec mpremote mount '{{src_folder}}' exec 'import main'

