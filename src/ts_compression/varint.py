def zigzag_encode(value: int) -> int:
    """Mapeia inteiros com sinal para inteiros sem sinal de forma que
    valores pequenos em magnitude (positivos ou negativos) produzam
    numeros pequenos -- essencial para que deltas negativos (comuns em
    series temporais que oscilam) comprimam bem com varint."""
    return (value << 1) ^ (value >> 63)


_zigzag_encode = zigzag_encode


def zigzag_decode(value: int) -> int:
    return (value >> 1) ^ -(value & 1)


def encode_varint(value: int) -> bytes:
    """Codifica um inteiro nao-negativo em formato varint (7 bits uteis
    por byte, bit mais significativo indica continuacao) -- o mesmo
    esquema usado por Protocol Buffers."""
    if value < 0:
        raise ValueError("encode_varint espera um valor nao-negativo (use zigzag antes para valores com sinal)")
    out = bytearray()
    while True:
        byte = value & 0x7F
        value >>= 7
        if value:
            out.append(byte | 0x80)
        else:
            out.append(byte)
            break
    return bytes(out)


def decode_varint(data: bytes, offset: int) -> tuple:
    """Decodifica um varint a partir de `offset`; retorna (valor, novo_offset)."""
    result = 0
    shift = 0
    pos = offset
    while True:
        byte = data[pos]
        result |= (byte & 0x7F) << shift
        pos += 1
        if not (byte & 0x80):
            break
        shift += 7
    return result, pos


def encode_signed_varint(value: int) -> bytes:
    return encode_varint(_zigzag_encode(value))


def decode_signed_varint(data: bytes, offset: int) -> tuple:
    raw, new_offset = decode_varint(data, offset)
    return zigzag_decode(raw), new_offset
