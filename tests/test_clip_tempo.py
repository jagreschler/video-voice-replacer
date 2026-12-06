import math

from video_voice_replacer.clip_tempo import (
    ATEMPO_MAX,
    ATEMPO_MIN,
    FASTEST_SPEED,
    SLOWEST_SPEED,
    atempo_chain,
    length_is_close,
    speed_factor,
)


def test_speed_factor_clamps_the_slow_end():
    factor = speed_factor(source_seconds=0.4, target_seconds=2.0)

    assert factor == SLOWEST_SPEED


def test_speed_factor_clamps_the_fast_end():
    factor = speed_factor(source_seconds=2.0, target_seconds=0.4)

    assert factor == FASTEST_SPEED


def test_speed_factor_keeps_a_ratio_inside_the_limits():
    factor = speed_factor(source_seconds=1.0, target_seconds=0.8)

    assert factor == 1.25


def test_atempo_chain_for_a_fast_factor_stays_in_range():
    _assert_chain(4.0)


def test_atempo_chain_for_a_slow_factor_stays_in_range():
    _assert_chain(0.2)


def test_a_line_within_five_percent_is_close():
    close = length_is_close(source_seconds=1.04, target_seconds=1.0)

    assert close


def test_a_line_past_five_percent_is_not_close():
    close = length_is_close(source_seconds=1.06, target_seconds=1.0)

    assert not close


def _assert_chain(factor):
    filters = atempo_chain(factor)
    product = 1.0
    for value in filters:
        assert value >= ATEMPO_MIN
        assert value <= ATEMPO_MAX
        product = product * value
    assert math.isclose(product, factor, rel_tol=1e-9)
