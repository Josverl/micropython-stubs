# Set the time, mount the src directory; and enter the repl.
# Ctrl-J will run main.py on the device
exec mpremote rtc mount '{{src_folder}}' repl --inject-code "exec(open('main.py').read())\n"
