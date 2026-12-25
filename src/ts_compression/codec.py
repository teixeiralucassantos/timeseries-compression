from typing import List, Tuple

from .varint import encode_varint, decode_varint, encode_signed_varint, decode_signed_varint


class CorruptedStreamError(Exception):
    pass


def encode_series(points: List[Tuple[int, int]]) -> bytes:
    """Codifica uma serie temporal de pontos (timestamp_epoch_segundos,
    valor_inteiro) usando delta-of-delta para timestamps e delta simples
    para valores, no estilo simplificado do algoritmo Gorilla (Facebook)
    usado em bancos de series temporais como o Prometheus/InfluxDB.

    Series temporais tipicamente tem timestamps em intervalos quase
    regulares (ex: uma leitura a cada 60s): a segunda derivada
    (delta-of-delta) dessas series e quase sempre zero, o que comprime
    excepcionalmente bem com varint (um valor zero vira um unico byte).
    Valores de sensores tambem costumam variar pouco entre leituras
    consecutivas, entao o delta simples do valor tambem tende a ser
    pequeno.
    """
    if not points:
        return encode_varint(0)

    out = bytearray()
    out += encode_varint(len(points))
    out += encode_signed_varint(points[0][0])
    out += encode_signed_varint(points[0][1])

    prev_timestamp = points[0][0]
    prev_value = points[0][1]
    prev_delta_t = None

    for timestamp, value in points[1:]:
        delta_t = timestamp - prev_timestamp
        delta_v = value - prev_value
        if prev_delta_t is None:
            out += encode_signed_varint(delta_t)
        else:
            out += encode_signed_varint(delta_t - prev_delta_t)
        out += encode_signed_varint(delta_v)

        prev_delta_t = delta_t
        prev_timestamp = timestamp
        prev_value = value

    return bytes(out)


def decode_series(data: bytes) -> List[Tuple[int, int]]:
    count, offset = decode_varint(data, 0)
    if count == 0:
        return []

    first_timestamp, offset = decode_signed_varint(data, offset)
    first_value, offset = decode_signed_varint(data, offset)
    points = [(first_timestamp, first_value)]

    prev_timestamp = first_timestamp
    prev_value = first_value
    prev_delta_t = None

    for i in range(1, count):
        if prev_delta_t is None:
            delta_t, offset = decode_signed_varint(data, offset)
        else:
            delta_delta_t, offset = decode_signed_varint(data, offset)
            delta_t = prev_delta_t + delta_delta_t
        delta_v, offset = decode_signed_varint(data, offset)

        timestamp = prev_timestamp + delta_t
        value = prev_value + delta_v
        points.append((timestamp, value))

        prev_delta_t = delta_t
        prev_timestamp = timestamp
        prev_value = value

    if offset != len(data):
        raise CorruptedStreamError("bytes restantes apos decodificar o numero declarado de pontos")

    return points


def compression_ratio(points: List[Tuple[int, int]]) -> float:
    """Razao entre o tamanho codificado e o tamanho de uma representacao
    ingenua (8 bytes para timestamp + 8 bytes para valor, por ponto)."""
    naive_size = len(points) * 16
    if naive_size == 0:
        return 1.0
    encoded_size = len(encode_series(points))
    return encoded_size / naive_size
