import pytest

from ts_compression.varint import (
    encode_varint,
    decode_varint,
    encode_signed_varint,
    decode_signed_varint,
    zigzag_encode,
    zigzag_decode,
)
from ts_compression.codec import encode_series, decode_series, compression_ratio, CorruptedStreamError


def test_varint_round_trip_small_values():
    for value in [0, 1, 127, 128, 300, 16384]:
        encoded = encode_varint(value)
        decoded, offset = decode_varint(encoded, 0)
        assert decoded == value
        assert offset == len(encoded)


def test_zigzag_round_trip_negative_and_positive():
    for value in [-1000, -1, 0, 1, 1000]:
        assert zigzag_decode(zigzag_encode(value)) == value


def test_signed_varint_round_trip():
    for value in [-500, -1, 0, 1, 500, 123456]:
        encoded = encode_signed_varint(value)
        decoded, offset = decode_signed_varint(encoded, 0)
        assert decoded == value


def test_empty_series_round_trip():
    assert decode_series(encode_series([])) == []


def test_single_point_round_trip():
    points = [(1000, 42)]
    assert decode_series(encode_series(points)) == points


def test_regular_interval_series_round_trip():
    points = [(1000 + i * 60, 20 + (i % 3)) for i in range(100)]
    assert decode_series(encode_series(points)) == points


def test_irregular_interval_series_round_trip():
    points = [(1000, 10), (1007, 15), (1050, 9), (2000, -5)]
    assert decode_series(encode_series(points)) == points


def test_negative_values_round_trip():
    points = [(1000, -100), (1060, -50), (1120, 0), (1180, 75)]
    assert decode_series(encode_series(points)) == points


def test_regular_series_compresses_better_than_naive_representation():
    points = [(1000 + i * 60, 20) for i in range(1000)]
    ratio = compression_ratio(points)
    assert ratio < 0.2  # delta-of-delta constante deve comprimir muito bem


def test_corrupted_stream_with_extra_bytes_raises():
    points = [(1000, 1), (1060, 2)]
    encoded = encode_series(points) + b"\x00\x01\x02"
    with pytest.raises(CorruptedStreamError):
        decode_series(encoded)
