"""Attribute sampling with exact hypergeometric math, so small populations are handled correctly."""
import random
from math import ceil, comb, prod


def chance_of_missing(population, exceptions, n):
    """Probability that a random sample of n contains none of the exceptions."""
    # Same value as comb(population - exceptions, n) / comb(population, n), without huge integers.
    few, many = sorted((exceptions, n))
    return prod((population - many - i) / (population - i) for i in range(few)) if few + many <= population else 0.0


def sample_size(population, confidence=0.95, tolerable=0.05):
    """Smallest n where finding zero exceptions supports 'the rate is below tolerable'."""
    if population == 0:
        return 0
    bad = max(1, ceil(population * tolerable))
    low, high = 1, population
    while low < high:
        mid = (low + high) // 2
        if chance_of_missing(population, bad, mid) <= 1 - confidence:
            high = mid
        else:
            low = mid + 1
    return low


def upper_bound(population, n, found, confidence=0.95):
    """Highest exception count in the population still consistent with the sample (one-sided)."""
    total = comb(population, n)

    def at_most_found(k):
        return sum(comb(k, i) * comb(population - k, n - i) for i in range(found + 1)) / total

    low, high = found, population - (n - found)
    while low < high:
        mid = (low + high + 1) // 2
        if at_most_found(mid) > 1 - confidence:
            low = mid
        else:
            high = mid - 1
    return low


def pick(item_ids, n, seed):
    """Reproducible sample. The same seed and population always give the same items."""
    return sorted(random.Random(seed).sample(sorted(item_ids), n))
