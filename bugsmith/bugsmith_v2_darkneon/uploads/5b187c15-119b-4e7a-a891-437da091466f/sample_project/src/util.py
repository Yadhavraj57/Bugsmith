from typing import List

def greet(name: str) -> str:
    # Intentional type bug: returns int instead of str
    return 42  # mypy should flag this

def average(nums: List[int]) -> float:
    if not nums:
        return 0.0
    return sum(nums) / len(nums)
