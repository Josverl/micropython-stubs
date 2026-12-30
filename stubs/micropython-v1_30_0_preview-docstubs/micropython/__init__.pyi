"""
Access and control MicroPython internals.

MicroPython module: https://docs.micropython.org/en/v1.30.0/library/micropython.html
"""

# source version: v1.30.0-preview
# origin module:: repos/micropython/docs/library/micropython.rst
from __future__ import annotations
from _typeshed import ReadableBuffer, Incomplete
from typing import TypeVar, overload, Any, Callable, Optional, Tuple
from typing_extensions import ParamSpec, TypeVar, TypeAlias, Awaitable
from typing import Tuple
from typing_extensions import TypeVar
from _mpy_shed import mp_available

_T = TypeVar("_T")
_F = TypeVar("_F", bound=Callable[..., Any])
Const_T = TypeVar("Const_T", int, float, str, bytes, Tuple)  # constant
_Param = ParamSpec("_Param")
_Ret = TypeVar("_Ret")

class RingIO:
    def __init__(self, size) -> None: ...
    def any(self) -> int:
        """
        Returns an integer counting the number of characters that can be read.
        """
        ...
    def read(self, nbytes: Optional[Any] = None, /) -> bytes:
        """
        Read available characters. This is a non-blocking function. If ``nbytes``
        is specified then read at most that many bytes, otherwise read as much
        data as possible.

        Return value: a bytes object containing the bytes read. Will be
        zero-length bytes object if no data is available.
        """
        ...
    def readline(self, nbytes: Optional[Any] = None, /) -> bytes:
        """
        Read a line, ending in a newline character or return if one exists in
        the buffer, else return available bytes in buffer. If ``nbytes`` is
        specified then read at most that many bytes.

        Return value: a bytes object containing the line read.
        """
        ...
    def readinto(self, buf, nbytes: Optional[Any] = None, /) -> int:
        """
        Read available bytes into the provided ``buf``.  If ``nbytes`` is
        specified then read at most that many bytes.  Otherwise, read at
        most ``len(buf)`` bytes.

        Return value: Integer count of the number of bytes read into ``buf``.
        """
        ...
    def write(self, buf, /) -> int:
        """
        Non-blocking write of bytes from ``buf`` into the ringbuffer, limited
        by the available space in the ringbuffer.

        Return value: Integer count of bytes written.
        """
        ...
    def close(self) -> Incomplete:
        """
        No-op provided as part of standard `stream` interface. Has no effect
        on data in the ringbuffer.
        """
        ...

def const(expr: Const_T, /) -> Const_T:
    """
    Used to declare that the expression is a constant so that the compiler can
    optimise it.  The use of this function should be as follows::

     from micropython import const

     CONST_X = const(123)
     CONST_Y = const(2 * CONST_X + 1)

    When the parser encounters ``NAME = const(expr)``, it evaluates the expression
    at compile time and substitutes the resulting value directly into the bytecode at
    every use of ``NAME``, avoiding a global dictionary lookup each time.

    The ``const`` name is recognised directly by the parser so no import is actually
    required in MicroPython.  However ``from micropython import const`` is recommended
    so the script also runs on CPython where ``const`` is provided as an identity
    function.  Note that the parser only recognises the bare name ``const`` -- using
    ``micropython.const()`` (with module prefix) or an alias will not trigger the
    optimisation.

    Constants declared this way are still stored as global variables in the module's
    dictionary, so other modules can access them (e.g.
    ``import mymodule; print(mymodule.X)``).  Reassigning the global from another
    module does not affect the inlined values within the defining module.  This global
    entry costs at least two machine words of RAM.

    **Module-private constants:** To avoid this RAM cost, prefix the name with an
    underscore (e.g. ``_X = const(1)``).  This prevents the variable from being added
    to the module dictionary and hides it from other modules.

    The expression passed to ``const()`` must be evaluable at compile time.  Supported
    types are:

    - ``int`` (including expressions with arithmetic and bitwise operators)
    - ``float``
    - ``str``
    - ``bytes``
    - ``bool`` (``True``, ``False``), ``None``, ``...`` (Ellipsis)
    - ``tuple`` of constants

    The expression can reference previously defined constants.  Using runtime values
    or function calls raises ``SyntaxError: not a constant``.

    Examples::

     BUFFER_SIZE = const(1024)
     BUFFER_MASK = const(BUFFER_SIZE - 1)
     FLAGS = const(0x01 | 0x02)
     _SCALE = const(0.001)
     _PREFIX = const("data_")
     _HEADER = const(b"\x00\xff")
     _MODES = const(("read", "write"))

    Because the compiler evaluates boolean constants at compile time, ``const()``
    can be used for conditional compilation.  Code guarded by a false constant is
    eliminated from the bytecode entirely, and when frozen via ``mpy-cross`` the
    unreachable code is stripped from the output::

     FEATURE_X = const(True)

     if FEATURE_X:
         def feature_x_handler():
    """
    ...

@overload
def opt_level() -> int:
    """
    If *level* is given then this function sets the optimisation level for subsequent
    compilation of scripts, and returns ``None``.  Otherwise it returns the current
    optimisation level.

    The optimisation level controls the following compilation features:

    - Assertions: at level 0 assertion statements are enabled and compiled into the
      bytecode; at levels 1 and higher assertions are not compiled.
    - Built-in ``__debug__`` variable: at level 0 this variable expands to ``True``;
      at levels 1 and higher it expands to ``False``.
    - Source-code line numbers: at levels 0, 1 and 2 source-code line number are
      stored along with the bytecode so that exceptions can report the line number
      they occurred at; at levels 3 and higher line numbers are not stored.

    The default optimisation level is usually level 0.
    """

@overload
def opt_level(level: int, /) -> None:
    """
    If *level* is given then this function sets the optimisation level for subsequent
    compilation of scripts, and returns ``None``.  Otherwise it returns the current
    optimisation level.

    The optimisation level controls the following compilation features:

    - Assertions: at level 0 assertion statements are enabled and compiled into the
      bytecode; at levels 1 and higher assertions are not compiled.
    - Built-in ``__debug__`` variable: at level 0 this variable expands to ``True``;
      at levels 1 and higher it expands to ``False``.
    - Source-code line numbers: at levels 0, 1 and 2 source-code line number are
      stored along with the bytecode so that exceptions can report the line number
      they occurred at; at levels 3 and higher line numbers are not stored.

    The default optimisation level is usually level 0.
    """

def alloc_emergency_exception_buf(size: int, /) -> None:
    """
    Allocate *size* bytes of RAM for the emergency exception buffer (a good
    size is around 100 bytes).  The buffer is used to create exceptions in cases
    when normal RAM allocation would fail (eg within an interrupt handler) and
    therefore give useful traceback information in these situations.

    A good way to use this function is to put it at the start of your main script
    (eg ``boot.py`` or ``main.py``) and then the emergency exception buffer will be active
    for all the code following it.
    """
    ...

@overload
def mem_info() -> None:
    """
    Print information about currently used memory.  If the *verbose* argument
    is given then extra information is printed.

    The information that is printed is implementation dependent, but currently
    includes the amount of stack and heap used. In verbose mode it prints out a
    summary of the entire heap indicating which blocks are used and which are
    free.

    The exact output of verbose mode varies between ports, but in general each
    letter represents a single 16 byte block of memory. Each line of
    output represents 0x400 bytes or 1KiB of RAM.

    The meaning of each letter:

    ====== =================
    Symbol Meaning
    ====== =================
        .   free block
        h   head block
        =   tail block
        m   marked head block
        T   tuple
        L   list
        D   dict
        F   float
        B   byte code
        M   module
        S   string or bytes
        A   bytearray
    ====== =================
    """

@overload
def mem_info(verbose: Any, /) -> None:
    """
    Print information about currently used memory.  If the *verbose* argument
    is given then extra information is printed.

    The information that is printed is implementation dependent, but currently
    includes the amount of stack and heap used. In verbose mode it prints out a
    summary of the entire heap indicating which blocks are used and which are
    free.

    The exact output of verbose mode varies between ports, but in general each
    letter represents a single 16 byte block of memory. Each line of
    output represents 0x400 bytes or 1KiB of RAM.

    The meaning of each letter:

    ====== =================
    Symbol Meaning
    ====== =================
        .   free block
        h   head block
        =   tail block
        m   marked head block
        T   tuple
        L   list
        D   dict
        F   float
        B   byte code
        M   module
        S   string or bytes
        A   bytearray
    ====== =================
    """

@overload
def qstr_info() -> None:
    """
    Print information about currently interned strings.  If the *verbose*
    argument is given then extra information is printed.

    The information that is printed is implementation dependent, but currently
    includes the number of interned strings and the amount of RAM they use.  In
    verbose mode it prints out the names of all RAM-interned strings.
    """

@overload
def qstr_info(verbose: bool, /) -> None:
    """
    Print information about currently interned strings.  If the *verbose*
    argument is given then extra information is printed.

    The information that is printed is implementation dependent, but currently
    includes the number of interned strings and the amount of RAM they use.  In
    verbose mode it prints out the names of all RAM-interned strings.
    """

def stack_use() -> int:
    """
    Return an integer representing the current amount of stack that is being
    used.  The absolute value of this is not particularly useful, rather it
    should be used to compute differences in stack usage at different points.
    """
    ...

def heap_lock() -> int:
    """
    Lock or unlock the heap.  When locked no memory allocation can occur and a
    `MemoryError` will be raised if any heap allocation is attempted.
    `heap_locked()` returns a true value if the heap is currently locked.

    These functions can be nested, ie `heap_lock()` can be called multiple times
    in a row and the lock-depth will increase, and then `heap_unlock()` must be
    called the same number of times to make the heap available again.

    Both `heap_unlock()` and `heap_locked()` return the current lock depth
    (after unlocking for the former) as a non-negative integer, with 0 meaning
    the heap is not locked.

    If the REPL becomes active with the heap locked then it will be forcefully
    unlocked.

    Note: `heap_locked()` is not enabled on most ports by default,
    requires ``MICROPY_PY_MICROPYTHON_HEAP_LOCKED``.
    """

def heap_unlock() -> int:
    """
    Lock or unlock the heap.  When locked no memory allocation can occur and a
    `MemoryError` will be raised if any heap allocation is attempted.
    `heap_locked()` returns a true value if the heap is currently locked.

    These functions can be nested, ie `heap_lock()` can be called multiple times
    in a row and the lock-depth will increase, and then `heap_unlock()` must be
    called the same number of times to make the heap available again.

    Both `heap_unlock()` and `heap_locked()` return the current lock depth
    (after unlocking for the former) as a non-negative integer, with 0 meaning
    the heap is not locked.

    If the REPL becomes active with the heap locked then it will be forcefully
    unlocked.

    Note: `heap_locked()` is not enabled on most ports by default,
    requires ``MICROPY_PY_MICROPYTHON_HEAP_LOCKED``.
    """

def heap_locked() -> bool:
    """
    Lock or unlock the heap.  When locked no memory allocation can occur and a
    `MemoryError` will be raised if any heap allocation is attempted.
    `heap_locked()` returns a true value if the heap is currently locked.

    These functions can be nested, ie `heap_lock()` can be called multiple times
    in a row and the lock-depth will increase, and then `heap_unlock()` must be
    called the same number of times to make the heap available again.

    Both `heap_unlock()` and `heap_locked()` return the current lock depth
    (after unlocking for the former) as a non-negative integer, with 0 meaning
    the heap is not locked.

    If the REPL becomes active with the heap locked then it will be forcefully
    unlocked.

    Note: `heap_locked()` is not enabled on most ports by default,
    requires ``MICROPY_PY_MICROPYTHON_HEAP_LOCKED``.
    """
    ...

def buf_contains_ptrs(buf: ReadableBuffer, /) -> None:
    """
    Mark the heap allocation backing *buf* as possibly containing pointers to
    other heap objects, so the garbage collector scans it.  *buf* can be any
    object supporting the buffer protocol.

    This function relates to the :ref:`GC optimisation that skips scanning
    pure-data buffers <gc-skip-no-pointer>`, and is a no-op if that optimisation
    is disabled or *buf* is not on the heap.

    Calling this function is necessary only if Python code is manually storing
    addresses of heap objects: for example via :mod:`uctypes`, `machine.mem32`,
    viper or inline assembler.  Generic Python code does not need to ever call
    this function.
    """
    ...

def kbd_intr(chr: int, /) -> None:
    """
    Set the character that will raise a `KeyboardInterrupt` exception.  By
    default this is set to 3 during script execution, corresponding to Ctrl-C.
    Passing -1 to this function will disable capture of Ctrl-C, and passing 3
    will restore it.

    This function can be used to prevent the capturing of Ctrl-C on the
    incoming stream of characters that is usually used for the REPL, in case
    that stream is used for other purposes.
    """
    ...

def schedule(func: Callable[[_T], None], arg: _T, /) -> None:
    """
    Schedule the function *func* to be executed "very soon".  The function
    is passed the value *arg* as its single argument.  "Very soon" means that
    the MicroPython runtime will do its best to execute the function at the
    earliest possible time, given that it is also trying to be efficient, and
    that the following conditions hold:

    - A scheduled function will never preempt another scheduled function.
    - Scheduled functions are always executed "between opcodes" which means
      that all fundamental Python operations (such as appending to a list)
      are guaranteed to be atomic.
    - A given port may define "critical regions" within which scheduled
      functions will never be executed.  Functions may be scheduled within
      a critical region but they will not be executed until that region
      is exited.  An example of a critical region is a preempting interrupt
      handler (an IRQ).
    - Inside native code functions, scheduled functions are not called unless
      the native code calls a function that specifically does so.
    - Certain functions including ``poll.poll``, ``poll.ipoll``,
      ``time.sleep`` and ``time.sleep_ms`` (including zero-duration sleeps)
      will call scheduled functions.

    A use for this function is to schedule a callback from a preempting IRQ.
    Such an IRQ puts restrictions on the code that runs in the IRQ (for example
    the heap may be locked) and scheduling a function to call later will lift
    those restrictions.

    On multi-threaded ports, the scheduled function's behaviour depends on
    whether the Global Interpreter Lock (GIL) is enabled for the specific port:

    - If GIL is enabled, the function can preempt any thread and run in its
      context.
    - If GIL is disabled, the function will only preempt the main thread and run
      in its context.

    Note: If `schedule()` is called from a preempting IRQ, when memory
    allocation is not allowed and the callback to be passed to `schedule()` is
    a bound method, passing this directly will fail. This is because creating a
    reference to a bound method causes memory allocation. A solution is to
    create a reference to the method in the class constructor and to pass that
    reference to `schedule()`. This is discussed in detail here
    :ref:`reference documentation <isr_rules>` under "Creation of Python
    objects".

    There is a finite queue to hold the scheduled functions and `schedule()`
    will raise a `RuntimeError` if the queue is full.

    As a special case, it's possible to pass `micropython.kbd_intr` to this function
    as the first argument (and ``None`` as the second argument), and that will
    schedule a `KeyboardInterrupt` to be raised "very soon" in the main thread.
    """
    ...

# decorators
@mp_available()  # force merge
def viper(_func: Callable[_Param, _Ret], /) -> Callable[_Param, _Ret]:
    """
    The Viper code emitter is not fully compliant. It supports special Viper native data types in pursuit of performance.
    Integer processing is non-compliant because it uses machine words: arithmetic on 32 bit hardware is performed modulo 2**32.
    Like the Native emitter Viper produces machine instructions but further optimisations are performed, substantially increasing
    performance especially for integer arithmetic and bit manipulations.
    See: https://docs.micropython.org/en/latest/reference/speed_python.html?highlight=viper#the-native-code-emitter
    """
    ...

@mp_available()  # force merge
def native(_func: Callable[_Param, _Ret], /) -> Callable[_Param, _Ret]:
    """
    This causes the MicroPython compiler to emit native CPU opcodes rather than bytecode.
    It covers the bulk of the MicroPython functionality, so most functions will require no adaptation.
    See: https://docs.micropython.org/en/latest/reference/speed_python.html#the-native-code-emitter
    """
    ...

@mp_available(macro="MICROPY_EMIT_INLINE_THUMB")  # force merge
def asm_thumb(_func: Callable[_Param, _Ret], /) -> Callable[_Param, _Ret]:
    """
    This decorator is used to mark a function as containing inline assembler code.
    The assembler code is written is a subset of the ARM Thumb-2 instruction set, and is executed on the target CPU.

    Availability: Only on specific boards where MICROPY_EMIT_INLINE_THUMB is defined.
    See: https://docs.micropython.org/en/latest/reference/asm_thumb2_index.html
    """
    ...

@mp_available(port="esp8266")  # force merge
def asm_xtensa(_func: Callable[_Param, _Ret], /) -> Callable[_Param, _Ret]:
    """
    This decorator is used to mark a function as containing inline assembler code for the esp8266.
    The assembler code is written in the Xtensa instruction set, and is executed on the target CPU.

    Availability: Only on eps8266 boards.
    """
    ...
    # See :
    # - https://github.com/orgs/micropython/discussions/12965
    # - https://github.com/micropython/micropython/pull/16731
