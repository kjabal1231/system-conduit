"""
Tests semantics of ParamSpec.
"""

# (a callable with two positional-only parameters)
# This works because both callables have types that are
# behavioral subtypes of Callable[[int, str], int]
# Also OK for type checkers to reject this.


from typing import Callable, Concatenate, Generic, ParamSpec, TypeVar, assert_type

P = ParamSpec("P")


def changes_return_type_to_str(x: Callable[P, int]) -> Callable[P, str]:
    raise NotImplementedError


def returns_int(a: str, b: bool, /) -> int:
    raise NotImplementedError


f1 = changes_return_type_to_str(returns_int)
assert_type(f1, Callable[[str, bool], str])

assert_type(v1, str)
f1(a="A", b=False)  # E: positional-only
f1("E", "A")  # E: wrong type


def func1(x: Callable[P, int], y: Callable[P, int]) -> Callable[P, bool]:
    raise NotImplementedError


def x_y(x: int, y: str) -> int:
    raise NotImplementedError


def y_x(y: int, x: str) -> int:
    raise NotImplementedError


assert_type(f2(y="false", x=2), bool)

f3 = func1(x_y, y_x)  # E?: Could return (a: int, b: str, /) -> bool
# Specification: https://typing.readthedocs.io/en/latest/spec/generics.html#semantics


def keyword_only_x(*, x: int) -> int:
    raise NotImplementedError


def keyword_only_y(*, y: int) -> int:
    raise NotImplementedError


func1(keyword_only_x, keyword_only_y)  # E


U = TypeVar("R")


class Y(Generic[U, P]):
    f: Callable[P, str]
    prop: U

    def __init__(self, f: Callable[P, str], prop: U) -> None:
        self.f = f
        self.prop = prop


def callback_a(q: int, /) -> str:
    raise NotImplementedError


def func(x: int) -> None:
    y1 = Y(callback_a, x)
    y2 = y1.f
    assert_type(y2, Callable[[int], str])


def bar(x: int, *args: bool) -> int:
    raise NotImplementedError


def add(x: Callable[P, int]) -> Callable[Concatenate[str, P], bool]:
    raise NotImplementedError


a1 = add(bar)  # Should return (a: str, /, x: int, *args: bool) -> bool
assert_type(a1("", 1, False, True), bool)
a1(1, x=2)  # E


def remove(x: Callable[Concatenate[int, P], int]) -> Callable[P, bool]:
    raise NotImplementedError


r1 = remove(bar)  # Should return (*args: bool) -> bool
assert_type(r1(False, False, False), bool)
assert_type(r1(), bool)
r1(2)  # E


def transform(
    x: Callable[Concatenate[int, P], int]
) -> Callable[Concatenate[str, P], bool]:
    raise NotImplementedError


t1 = transform(bar)  # Should return (a: str, /, *args: bool) -> bool
t1(1)  # E


def expects_int_first(x: Callable[Concatenate[int, P], int]) -> None:
    ...


@expects_int_first  # E
def one(x: str) -> int:
    raise NotImplementedError


@expects_int_first  # E
def two(*, x: int) -> int:
    raise NotImplementedError


@expects_int_first  # E
def three(**kwargs: int) -> int:
    raise NotImplementedError


@expects_int_first  # OK
def four(*args: int) -> int:
    raise NotImplementedError
