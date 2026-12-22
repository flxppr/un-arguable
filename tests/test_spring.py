import pytest

from unarguable.spring import Spring


def run(spring, dt=1 / 60, seconds=3.0):
    path = []
    for _ in range(int(seconds / dt)):
        moving = spring.step(dt)
        path.append(spring.value)
        if not moving:
            break
    return path


def test_it_overshoots_a_little_and_settles():
    s = Spring(100)
    s.target = 500
    path = run(s)
    assert 505 < max(path) < 540 and s.value == 500 and len(path) < 60   # done within a second


def test_no_bounce_when_fully_damped():
    s = Spring(100, damping=1)
    s.target = 500
    assert max(run(s)) <= 500.01


@pytest.mark.parametrize("dt", [1 / 240, 1 / 30, 0.09, 5])
def test_slow_frames_cannot_break_it(dt):
    s = Spring(0)
    s.target = 100
    assert min(run(s, dt, 300 * dt)) > -20 and s.value == 100


def test_a_new_target_keeps_its_speed():
    s = Spring(0)
    s.target = 100
    for _ in range(6):
        s.step(1 / 60)
    before, speed = s.value, s.speed
    s.target = 0
    s.step(1 / 240)
    assert speed > 0 and s.value > before   # still carried on for a moment
