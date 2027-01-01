""" """

from __future__ import annotations

from _typeshed import Incomplete
from rp2 import bootsel_button
from rp2.DMA import DMA
from rp2.Flash import Flash
from rp2.PIO import PIO
from rp2.StateMachine import StateMachine
from typing_extensions import Awaitable, TypeAlias, TypeVar

class HSTX:
    """
    Gets the singleton object for accessing the HSTX peripheral.
    """
    def __init__(self) -> None: ...
    def pack_csr(self, default=None, **kwargs) -> Incomplete:
        """
        Pack the values provided in the keyword arguments into the named fields of a new control
        and status register (CSR) value. Any field that is not provided will be set to its value
        in *default*, or to the register's reset value if *default* is not given.

        The keys for the keyword arguments can be any key returned by
        :meth:`HSTX.unpack_csr()`. The writable values are:

        - *enable*: ``bool`` Enable the HSTX peripheral (default: ``False``).

        - *expand_enable*: ``bool`` Enable the command expander (default: ``False``).

        - *coupled_mode*: ``bool`` Enable the PIO-to-HSTX connection (default: ``False``).

        - *coupled_select*: ``int`` Select which PIO instance to couple to (0-2, default: ``0``).

        - *shift*: ``int`` Number of bits to right-rotate the output shift register by each
          cycle (0-31, default: ``6``).

        - *n_shifts*: ``int`` Number of shifts to perform before reloading the shift register
          (0-31, with 0 meaning shift 32 times, default: ``5``).

        - *clk_phase*: ``int`` Initial phase of the generated HSTX clock (0-15, default: ``0``).

        - *clk_div*: ``int`` Clock period of the generated HSTX clock, in system clock cycles
          (0-15, with 0 meaning *clk_div* of 16, default: ``1``).
        """
        ...
    def pack_bit(self, default=None, **kwargs) -> Incomplete:
        """
        Pack the values provided in the keyword arguments into the named fields of a new output
        bit register value. Any field that is not provided will be set to its value in *default*,
        or to the register's reset value if *default* is not given.

        The keys for the keyword arguments can be any key returned by
        :meth:`HSTX.unpack_bit()`. The writable values are:

        - *sel_p*: ``int`` Data bit to output for the first half (positive phase) of the HSTX
          clock cycle (0-31, default: ``0``).

        - *sel_n*: ``int`` Data bit to output for the second half (negative phase) of the HSTX
          clock cycle (0-31, default: ``0``).

        - *inv*: ``bool`` Invert the output value (default: ``False``).

        - *clk*: ``bool`` Output the generated clock instead of a data bit (default: ``False``).
        """
        ...
    def pack_expand_shift(self, default=None, **kwargs) -> Incomplete:
        """
        Pack the values provided in the keyword arguments into the named fields of a new command
        expander shift register value. Any field that is not provided will be set to its value
        in *default*, or to the register's reset value if *default* is not given.

        The keys for the keyword arguments can be any key returned by
        :meth:`HSTX.unpack_expand_shift()`. The writable values are:

        - *raw_shift*: ``int`` Number of bits to right-rotate the command expander's shift
          register by each shift when using the raw data command (0-31, default: ``0``).

        - *raw_n_shifts*: ``int`` Number of shifts to perform when using the raw data command
          before reloading the shift register (0-31, with 0 meaning shift 32 times,
          default: ``1``).

        - *enc_shift*: ``int`` Number of bits to right-rotate the command expander's shift
          register by each shift when using an encoder (eg. TMDS) command (0-31,
          default: ``0``).

        - *enc_n_shifts*: ``int`` Number of shifts to perform when using an encoder (eg. TMDS)
          command before reloading the shift register (0-31, with 0 meaning shift 32 times,
          default: ``1``).
        """
        ...
    def pack_expand_tmds(self, default=None, **kwargs) -> Incomplete:
        """
        Pack the values provided in the keyword arguments into the named fields of a new TMDS
        encoder register value. Any field that is not provided will be set to its value in
        *default*, or to the register's reset value if *default* is not given.

        The keys for the keyword arguments can be any key returned by
        :meth:`HSTX.unpack_expand_tmds()`. The writable values are:

        - *l0_rot*: ``int`` Number of bits to right-rotate the command expander's shift register
          to align the MSB for lane 0 (0-31, default: ``0``).

        - *l0_nbits*: ``int`` Number of bits to use for lane 0 (0-7, corresponding to 1-8 bits,
          default: ``0``).

        - *l1_rot*: ``int`` Number of bits to right-rotate the command expander's shift register
          to align the MSB for lane 1 (0-31, default: ``0``).

        - *l1_nbits*: ``int`` Number of bits to use for lane 1 (0-7, corresponding to 1-8 bits,
          default: ``0``).

        - *l2_rot*: ``int`` Number of bits to right-rotate the command expander's shift register
          to align the MSB for lane 2 (0-31, default: ``0``).

        - *l2_nbits*: ``int`` Number of bits to use for lane 2 (0-7, corresponding to 1-8 bits,
          default: ``0``).
        """
        ...
    @staticmethod
    def unpack_csr(value) -> Incomplete:
        """
        Unpack the control and status register (CSR) *value* into a dictionary with key/value
        pairs for each of the fields in the register. This method will return values for all
        the keys that can be passed to :meth:`HSTX.pack_csr()`.
        """
        ...
    @staticmethod
    def unpack_bit(value) -> Incomplete:
        """
        Unpack the output bit register *value* into a dictionary with key/value pairs for each
        of the fields in the register. This method will return values for all the keys that can
        be passed to :meth:`HSTX.pack_bit()`.
        """
        ...
    @staticmethod
    def unpack_expand_shift(value) -> Incomplete:
        """
        Unpack the command expander's shift register *value* into a dictionary with key/value
        pairs for each of the fields in the register. This method will return values for all
        the keys that can be passed to :meth:`HSTX.pack_expand_shift()`.
        """
        ...
    @staticmethod
    def unpack_expand_tmds(value) -> Incomplete:
        """
        Unpack the command expander's TMDS encoder register *value* into a dictionary with
        key/value pairs for each of the fields in the register. This method will return values
        for all the keys that can be passed to :meth:`HSTX.pack_expand_tmds()`.
        """
        ...
    def put(self, value) -> Incomplete:
        """
        Push a word onto the HSTX FIFO. *value* is an integer.

        If the FIFO is full, this method will block until the HSTX has taken a word from the
        FIFO. Note that the HSTX only takes words from the FIFO while it is enabled.
        """
        ...
    def tx_fifo(self) -> int:
        """
        Returns the number of words in the HSTX FIFO. A value of 0 indicates the FIFO is empty.

        Useful for checking if there is space to push another word using :meth:`HSTX.put()`.
        """
        ...
