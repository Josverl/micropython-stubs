from typing_extensions import assert_type


def compare(other: object):
    return NotImplemented


try:
    pass
except IOError:
    pass


assert_type(hasattr(object(), "missing"), bool)
assert_type(isinstance(1, (int, str)), bool)
hasattr(object(), 123)  # type: ignore
isinstance(1, 123)  # type: ignore


def narrow_integer(value: object) -> int:
    if isinstance(value, int):
        assert_type(value, int)
        return value
    return 0


def keyword_answer(*, answer: int) -> int:
    return answer


options: dict[str, int] = {"answer": 42}
assert_type(options.copy(), dict[str, int])
options.update({"answer": 43})
options.update({"answer": "invalid"})  # type: ignore
assert_type(keyword_answer(**options), int)
