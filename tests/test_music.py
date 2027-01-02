import numpy as np

from reels.music import SR, lesson_number, make_music


def test_music_length_level_and_determinism():
    a = make_music(12.0, 3)
    assert a.shape == (int(12.0 * SR), 2)
    assert np.isfinite(a).all()
    assert 0.3 < np.max(np.abs(a)) <= 0.5 + 1e-6
    assert np.array_equal(a, make_music(12.0, 3))          # same lesson -> same music


def test_lessons_sound_different_and_fade():
    a, b = make_music(10.0, 3), make_music(10.0, 4)
    assert not np.allclose(a, b)
    assert np.max(np.abs(a[:100])) < 0.01                  # fades in from silence
    assert np.max(np.abs(a[-100:])) < 0.01                 # and out to silence


def test_music_stays_low_so_it_does_not_mask_speech():
    a = make_music(10.0, 5)[:, 0]
    spec = np.abs(np.fft.rfft(a)) ** 2
    f = np.fft.rfftfreq(len(a), 1 / SR)
    assert spec[f > 3000].sum() / spec.sum() < 0.01         # almost no energy in the speech-clarity band


def test_lesson_number():
    assert lesson_number("AI042") == 42 and lesson_number("x") == 0
