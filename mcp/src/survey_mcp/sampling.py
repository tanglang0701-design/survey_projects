from typing import TypeVar

T = TypeVar("T")


def evenly_sample(items: list[T], limit: int) -> list[T]:
    """确定性等距抽样，避免总是取到最早提交的样本。"""
    if limit <= 0 or not items:
        return []
    if len(items) <= limit:
        return items

    step = len(items) / limit
    sampled = []
    for index in range(limit):
        position = min(int(index * step), len(items) - 1)
        sampled.append(items[position])
    return sampled
