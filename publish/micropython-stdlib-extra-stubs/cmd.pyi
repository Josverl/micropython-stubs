"""
Module: 'cmd' from micropython-lib

location: python-stdlib/cmd/cmd.py
"""

from _typeshed import Incomplete

__all__ = ["Cmd"]

class Cmd:
    """A simple framework for writing line-oriented command interpreters.

    These are often useful for test harnesses, administrative tools, and
    prototypes that will later be wrapped in a more sophisticated interface.

    A Cmd instance or subclass instance is a line-oriented interpreter
    framework.  There is no good reason to instantiate Cmd itself; rather,
    it's useful as a superclass of an interpreter class you define yourself
    in order to inherit Cmd's methods and encapsulate action methods.

    """

    prompt = PROMPT
    identchars = IDENTCHARS
    ruler: str
    lastcmd: str
    intro: Incomplete
    doc_leader: str
    doc_header: str
    misc_header: str
    undoc_header: str
    nohelp: str
    use_rawinput: int
    stdin: Incomplete
    stdout: Incomplete
    cmdqueue: Incomplete
    def __init__(self, stdin=None, stdout=None) -> None:
        """Instantiate a line-oriented interpreter framework.

        The optional arguments stdin and stdout
        specify alternate input and output file objects; if not specified,
        sys.stdin and sys.stdout are used.

        """
    def cmdloop(self, intro=None) -> None:
        """Repeatedly issue a prompt, accept input, parse an initial prefix
        off the received input, and dispatch to action methods, passing them
        the remainder of the line as argument.

        """
    def precmd(self, line):
        """Hook method executed just before the command line is
        interpreted, but after the input prompt is generated and issued.

        """
    def postcmd(self, stop, line):
        """Hook method executed just after a command dispatch is finished."""
    def preloop(self) -> None:
        """Hook method executed once when the cmdloop() method is called."""
    def postloop(self) -> None:
        """Hook method executed once when the cmdloop() method is about to
        return.

        """
    def parseline(self, line):
        """Parse the line into a command name and a string containing
        the arguments.  Returns a tuple containing (command, args, line).
        'command' and 'args' may be None if the line couldn't be parsed.
        """
    def onecmd(self, line):
        """Interpret the argument as though it had been typed in response
        to the prompt.

        This may be overridden, but should not normally need to be;
        see the precmd() and postcmd() methods for useful execution hooks.
        The return value is a flag indicating whether interpretation of
        commands by the interpreter should stop.

        """
    def emptyline(self):
        """Called when an empty line is entered in response to the prompt.

        If this method is not overridden, it repeats the last nonempty
        command entered.

        """
    def default(self, line) -> None:
        """Called on an input line when the command prefix is not recognized.

        If this method is not overridden, it prints an error message and
        returns.

        """
    def get_names(self): ...
    def do_help(self, arg) -> None:
        """List available commands with "help" or detailed help with "help cmd"."""
    def print_topics(self, header, cmds, cmdlen, maxcol) -> None: ...
    def columnize(self, list, displaywidth: int = 80) -> None:
        """Display a list of strings as a compact set of columns.

        Each column is only as wide as necessary.
        Columns are separated by two spaces (one was not legible enough).
        """
