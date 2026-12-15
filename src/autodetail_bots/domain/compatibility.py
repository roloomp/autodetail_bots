from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum


class Compatibility(StrEnum):
    YES = "yes"
    NO = "no"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class Fitment:
    model_id: int
    year_from: int | None = None
    year_to: int | None = None

    def matches(self, model_id: int, year: int) -> bool:
        if self.model_id != model_id:
            return False
        if self.year_from is not None and year < self.year_from:
            return False
        return self.year_to is None or year <= self.year_to


def check_compatibility(fitments: Sequence[Fitment], model_id: int, year: int) -> Compatibility:
    """Подходит ли товар автомобилю.

    Нет записей о совместимости: UNKNOWN.
    Есть запись, подходящая по модели и году: YES.
    Записи есть, но ни одна не подошла: NO.
    """
    if not fitments:
        return Compatibility.UNKNOWN
    if any(f.matches(model_id, year) for f in fitments):
        return Compatibility.YES
    return Compatibility.NO
