from ._types import ObjTypes, PathTypes


class NoPathExistsError(KeyError):
    def __init__(self, obj: ObjTypes, path: PathTypes) -> None:
        self._obj = obj
        self._path = path
        super().__init__()

    def __str__(self) -> str:
        return repr(f"{self._obj!r} does not contain path '{self._path}'")


class NotPathLikeError(TypeError):
    def __init__(self, path: PathTypes) -> None:
        super().__init__(
            f"path argument must be one of '{PathTypes}', not '{type(path).__name__}'",
        )
