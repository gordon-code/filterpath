from collections import UserDict, defaultdict
from decimal import Decimal
from typing import Any, NamedTuple

import pytest

from filterpath import get
from filterpath._exceptions import NotPathLikeError


class SomeNamedTuple(NamedTuple):
    a: Any
    b: Any


class Object:
    def __init__(self, **attrs):
        for key, value in attrs.items():
            setattr(self, key, value)


class Unformattable:
    def __repr__(self):
        msg = "object should not be formatted"
        raise AssertionError(msg)

    __str__ = __repr__


UNFORMATTABLE = Unformattable()


@pytest.mark.parametrize(
    ("obj", "args", "expected"),
    [
        ({"one": {"two": {"three": 4}}}, ("one.two",), {"three": 4}),
        ({"one": {"two": {"three": 4}}}, ("one.two.three",), 4),
        ({"one": {"two": {"three": 4}}}, (["one", "two"],), {"three": 4}),
        ({"one": {"two": {"three": 4}}}, (["one", "two", "three"],), 4),
        ({"one": {"two": {"three": 4}}}, ("one.four",), None),
        ({"one": {"two": {"three": 4}}}, ("one.four.three", []), []),
        ({"one": {"two": {"three": 4}}}, ("one.four.0.a", [{"a": 1}]), [{"a": 1}]),
        ({"one": {"two": {"three": [{"a": 1}]}}}, ("one.four.three.0.a", []), []),
        ({"one": {"two": {"three": 4}}}, ("one.four.three",), None),
        ({"one": {"two": {"three": [{"a": 1}]}}}, ("one.four.three.0.a",), None),
        ({"one": {"two": {"three": 4}}}, ("one.four.three", 2), 2),
        ({"one": {"two": {"three": [{"a": 1}]}}}, ("one.four.three.0.a", 2), 2),
        ({"one": {"two": {"three": 4}}}, ("one.four.three", {"test": "value"}), {"test": "value"}),
        (
            {"one": {"two": {"three": [{"a": 1}]}}},
            ("one.four.three.0.a", {"test": "value"}),
            {"test": "value"},
        ),
        ({"one": {"two": {"three": 4}}}, ("one.four.three", "haha"), "haha"),
        ({"one": {"two": {"three": [{"a": 1}]}}}, ("one.four.three.0.a", "haha"), "haha"),
        ({"one": {"two": {"three": 4}}}, ("five",), None),
        ({"one": ["two", {"three": [4, 5]}]}, (["one", 1, "three", 1],), 5),
        ({"one": ["two", {"three": [4, 5]}]}, ("one.1.three.1",), 5),
        ({"one": ["two", {"three": [4, 5]}]}, ("one.1.three",), [4, 5]),
        (["one", {"two": {"three": [4, 5]}}], ("1.two.three.0",), 4),
        (["one", {"two": {"three": [4, [{"four": [5]}]]}}], ("1.two.three.1.0.four.0",), 5),
        (["one", {"two": {"three[1]": [4, [{"four": [5]}]]}}], ("1.two.three[1].0",), 4),
        (["one", {"two": {"three": [4, [{"four": [5]}], 6]}}], ("1.two.three.-2.0.four.0",), 5),
        (range(50), ("42",), 42),
        (range(50), ("-1",), 49),
        ([[[[[[[[[[42]]]]]]]]]], ("0.0.0.0.0.0.0.0.0.0",), 42),
        ([range(50)], ("0.42",), 42),
        ({"a": [{"b": range(50)}]}, ("a.0.b.42",), 42),
        (
            {"lev.el1": {"lev\\el2": {"level3": ["value"]}}},
            ("lev\\.el1.lev\\el2.level3.0",),
            "value",
        ),
        ({"a.1": 2, "a\\1": 3, "a\\.1": 4}, ("a\\.1",), 2),
        ({"a.1": 2, "a\\1": 3, "a\\.1": 4}, ("a\\\\1",), 3),
        ({"a.1": 2, "a\\1": 3, "a\\.1": 4}, ("a\\\\\\.1",), 4),
        ({"one": ["hello", "there"]}, ("one.bad.hello", []), []),
        ({"one": ["hello", None]}, ("one.1.hello",), None),
        (SomeNamedTuple(1, 2), ("a",), 1),
        (SomeNamedTuple(1, 2), ("0",), 1),
        (SomeNamedTuple({"c": {"d": 1}}, 2), ("a.c.d",), 1),
        ({}, ("update",), None),
        ([], ("extend",), None),
        ({(1,): {(2,): 3}}, ([(1,)],), {(2,): 3}),
        ({(1,): {(2,): 3}}, ([(1,), (2,)],), 3),
        ({object: 1}, ([object],), 1),
        ({object: {object: 1}}, ([object, object],), 1),
        ({object: {object: [1, 2, 3, {"a": "b"}]}}, ([object, object, "3.a"],), "b"),
        ({1: {"name": "John Doe"}}, ("1.name",), "John Doe"),
        (Object(), ("0.field",), None),
        (["1", 2, "c"], ("2.0",), None),
        (["1", 2, "c"], (".",), None),
        (["1", 2, "c"], ("0.",), "1"),
        ([{"": "a"}, 2, "c"], ("0.",), {"": "a"}),
        ([{"": "a"}, 2, "c"], ("0..",), "a"),
        ([{"": "a"}, 2, "c"], ("0...",), None),
        ({"": {"": "b"}}, (".",), {"": "b"}),
        ({"": {"": "b"}}, ("..",), "b"),
        ({"": {"": "b"}}, ("...",), None),
        ({None: 1}, ([None],), 1),
        (Object(), ("__name__",), None),
        (Object(), ("foo.__dict__",), None),
        (Object(), ("__len__",), None),
        ({}, ("__globals__",), None),
        ({}, ("__builtins__",), None),
        ([], ("__globals__",), None),
        ([], ("__builtins__",), None),
    ],
)
def test_get(obj, args, expected):
    assert get(obj, *args) == expected


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("a", [1, 2, {"b": [3, 4]}, {"b": [5, 6]}]),
        ("0", "c"),
        ("a.0", 1),
        ("a\\.0", 11),
        ("a\\\\\\.0", 12),
        ("a\\\\.0", 13),
        ("\\[0]", 9),
        ("\\\\[0]", 10),
        ("a.[]", [1, 2, {"b": [3, 4]}, {"b": [5, 6]}]),
        ("a.b", None),
        ("a.[b]", []),
        ("a.[4]", []),
        ("a.4", None),
        ("a.[z]", []),
        ("a.z", None),
        ("a.b.[]", None),
        ("[]", [[1, 2, {"b": [3, 4]}, {"b": [5, 6]}], "c", 9, 10, 11, 12, [13], {":0": 99}]),
        ("[].[]", [1, 2, {"b": [3, 4]}, {"b": [5, 6]}, 13, 99]),
        ("[].[].[]", [[3, 4], [5, 6]]),
        ("[].[].[].[]", [3, 4, 5, 6]),
        ("[].[].[].[].[]", []),
        ("a.[0]", [1]),
        ("a.[].0", []),
        ("a.b.0", None),
        ("a.2.b.0", 3),
        ("a.3.b.0", 5),
        ("a.[].b", [[3, 4], [5, 6]]),
        ("a.[].b.0", [3, 5]),
        ("a.[].b.[]", [3, 4, 5, 6]),
        ("x.:0", None),
        ("x.\\:0", 99),
        ("a.:", [1, 2, {"b": [3, 4]}, {"b": [5, 6]}]),
        ("a.::-1", [{"b": [5, 6]}, {"b": [3, 4]}, 2, 1]),
        ("a.0:2", [1, 2]),
        ("a.::2", [1, {"b": [3, 4]}]),
        ("a.1::2", [2, {"b": [5, 6]}]),
        ("a.1::2.[].b", [[5, 6]]),
        ("a.[1::2].b", [[5, 6]]),
        ("a.0:4:3", [1, {"b": [5, 6]}]),
        ("a.0:4:3:", None),
        ("a.[0:3].b", [[3, 4]]),
        ("a.[0:3].b.0", [3]),
    ],
)
def test_get_enhanced(path, expected):
    obj = {
        "a": [1, 2, {"b": [3, 4]}, {"b": [5, 6]}],
        0: "c",
        "[0]": 9,
        "\\[0]": 10,
        "a.0": 11,
        "a\\.0": 12,
        "a\\": [13],
        "x": {":0": 99},
    }
    assert get(obj, path) == expected


def test_get__should_not_populate_defaultdict():
    data = defaultdict(list)
    get(data, "a")
    assert data == {}


@pytest.mark.parametrize(
    ("obj", "path"),
    [
        (Object(), 1),
        (Object(), Object()),
    ],
)
def test_get__raises_type_error_for_non_pathlike(obj, path):
    with pytest.raises(TypeError, match="path argument must be one of 'str | list | tuple', not '.*'"):
        get(obj, path)


@pytest.mark.parametrize(
    ("obj", "path"),
    [
        ({"one": {"two": {"three": 4}}}, "one.four"),
        ({"one": {"two": {"three": 4}}}, "one.four.three"),
        ({"one": {"two": {"three": [{"a": 1}]}}}, "one.four.three.0.a"),
    ],
)
def test_get__raises_key_error_for_unfound(obj, path):
    with pytest.raises(KeyError, match=".* does not contain path '.*'"):
        get(obj, path, raise_if_unfound=True)


@pytest.mark.parametrize(
    ("obj", "path", "expected"),
    [
        ({"a.b": {"x": 1}}, [r"a\.b", "x"], 1),
        ({"a.b": {"x": 1}}, (r"a\.b", "x"), 1),
        ({"a.b": {"x": {"c.d": 2}}}, [r"a\.b.x", r"c\.d"], 2),
        ({"a": {"x": 1}}, ["a.", "x"], 1),
    ],
)
def test_get__sequence_path_keeps_components_after_separator(obj, path, expected):
    assert get(obj, path) == expected


def test_get__sequence_path_raises_for_unfound_after_escaped_separator():
    with pytest.raises(KeyError, match=r".* does not contain path '.*'"):
        get({"a.b": {"x": 1}}, [r"a\.b", "missing"], raise_if_unfound=True)


@pytest.mark.parametrize(
    ("obj", "path", "expected"),
    [
        ({"a.b": [1], "a": {"b": [2]}}, r"[a\.b]", [1]),
        ({"a.b": [{"x": 1}], "a": {"b": [{"x": 2}]}}, [r"[a\.b]", "x"], [1]),
        ({"a\\.b": [1], "a.b": [2]}, r"[a\\\.b]", [1]),
        ({"[0]": [1]}, r"[\[0]]", [1]),
        ({":0": [1]}, r"[\:0]", [1]),
    ],
)
def test_get__filter_key_is_unescaped_once(obj, path, expected):
    assert get(obj, path) == expected


@pytest.mark.parametrize(
    ("obj", "path", "expected"),
    [
        ([{"v": 7}, {"v": [{"id": 2}]}], "[].[v].id", [2]),
        ({"v": 7}, "[v].id", []),
        ({"v": 7}, "[v]", [7]),
        # Zero-dimensional memoryviews are indexable, but not iterable
        ({"a.b": memoryview(b"x").cast("B", shape=[])}, [r"[a\.b]", ()], [120]),
        ({"a.b": memoryview(b"x").cast("B", shape=[])}, [r"[a\.b]", "missing"], []),
    ],
)
def test_get__scalar_filter_result_respects_remaining_path(obj, path, expected):
    assert get(obj, path) == expected


@pytest.mark.parametrize(
    ("obj", "path", "expected"),
    [
        (UserDict({"a": 1, "b": 2}), "[]", [1, 2]),
        ({"m": UserDict({"a": {"x": 1}, "b": {"x": 2}})}, "[m].x", [1, 2]),
    ],
)
def test_get__filters_over_mapping_values(obj, path, expected):
    assert get(obj, path) == expected


@pytest.mark.parametrize(
    ("obj", "key", "expected"),
    [
        ({1: "one"}, 1.9, None),
        (["zero", "one"], 1.9, None),
        (["zero", "one"], Decimal("1.9"), None),
        ({1.9: "exact"}, 1.9, "exact"),
        (["zero", "one"], 1.0, "one"),
        (["zero", "one"], b"1", "one"),
    ],
)
def test_get__fractional_key_is_not_truncated(obj, key, expected):
    assert get(obj, [key]) == expected


@pytest.mark.parametrize(
    ("obj", "path", "default", "expected"),
    [
        ({"a": UNFORMATTABLE}, "a", None, UNFORMATTABLE),
        ({UNFORMATTABLE: 1}, [UNFORMATTABLE], None, 1),
        ([UNFORMATTABLE], "[]", None, [UNFORMATTABLE]),
        ({"a": UNFORMATTABLE}, "[a]", None, [UNFORMATTABLE]),
        ({}, "a", UNFORMATTABLE, UNFORMATTABLE),
        ({"a": UNFORMATTABLE}, "missing", None, None),
        ([{"v": UNFORMATTABLE}, {"v": [{"id": 2}]}], "[].[v].id", None, [2]),
    ],
    ids=["access", "key", "iterate", "scalar-filter", "default", "missing-default", "scalar-skip"],
)
def test_get__disabled_logging_does_not_format_objects(obj, path, default, expected):
    # Compare outside of the `assert` so that a failure doesn't try to format the object
    is_expected = get(obj, path, default) == expected
    assert is_expected
