SLOWEST_SPEED = 0.8
FASTEST_SPEED = 1.35
LENGTH_TOLERANCE = 0.05
ATEMPO_MIN = 0.5
ATEMPO_MAX = 2.0


def raw_speed_ratio(source_seconds, target_seconds):
    if target_seconds <= 0:
        return None
    ratio = source_seconds / target_seconds
    return ratio


def speed_factor(source_seconds, target_seconds):
    ratio = raw_speed_ratio(source_seconds, target_seconds)
    if ratio is None:
        return 1.0
    factor = ratio
    if factor < SLOWEST_SPEED:
        factor = SLOWEST_SPEED
    if factor > FASTEST_SPEED:
        factor = FASTEST_SPEED
    return factor


def factor_is_limited(source_seconds, target_seconds):
    ratio = raw_speed_ratio(source_seconds, target_seconds)
    if ratio is None:
        return False
    factor = speed_factor(source_seconds, target_seconds)
    limited = factor != ratio
    return limited


def length_is_close(source_seconds, target_seconds):
    if target_seconds <= 0:
        return True
    gap = abs(source_seconds - target_seconds)
    close = gap <= target_seconds * LENGTH_TOLERANCE
    return close


def atempo_chain(factor):
    filters = []
    remaining = factor
    while remaining > ATEMPO_MAX:
        filters.append(ATEMPO_MAX)
        remaining = remaining / ATEMPO_MAX
    while remaining < ATEMPO_MIN:
        filters.append(ATEMPO_MIN)
        remaining = remaining / ATEMPO_MIN
    filters.append(remaining)
    return filters
