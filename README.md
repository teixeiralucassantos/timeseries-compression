# Timeseries Compression

Codec de compressao para series temporais usando delta-of-delta nos
timestamps e delta simples nos valores, codificados em varint — uma
versao simplificada do algoritmo Gorilla (Facebook), usado por bancos de
series temporais como Prometheus e InfluxDB para armazenar metricas de
forma compacta.

## Funcionalidades

- `encode_series(pontos)`: codifica uma lista de pontos
  `(timestamp, valor)` em bytes compactos.
- `decode_series(bytes)`: decodifica de volta para a lista original de
  pontos, com reconstrucao exata (sem perdas).
- `compression_ratio(pontos)`: calcula a razao entre o tamanho codificado
  e uma representacao ingenua (8 bytes + 8 bytes por ponto).
- `varint.py`: implementacao de varint (codificacao de inteiro de tamanho
  variavel, como em Protocol Buffers) e zigzag encoding para representar
  inteiros negativos de forma compacta.

## Problema resolvido

Series temporais de metricas (ex: uma leitura de CPU a cada 15 segundos)
geram um volume enorme de dados ao longo do tempo. Armazenar cada ponto
como 8 bytes de timestamp + 8 bytes de valor desperdica espaco, porque
consecutivos timestamps normalmente diferem por um intervalo quase
constante (a segunda derivada — delta-of-delta — e quase sempre zero), e
valores de metricas tendem a variar pouco entre leituras consecutivas.
Codificando essas diferencas com varint (que usa poucos bytes para
numeros pequenos, inclusive zero), a compressao chega a ser muitas vezes
menor que a representacao ingenua para series com padrao regular.

## Arquitetura

- `src/ts_compression/varint.py` — codificacao varint (7 bits uteis por
  byte) e zigzag (mapeia inteiros com sinal para sem sinal preservando
  magnitude pequena).
- `src/ts_compression/codec.py` — `encode_series`/`decode_series`:
  aplica delta-of-delta aos timestamps e delta simples aos valores antes
  de codificar cada diferenca como varint com sinal.

## Instalacao

```powershell
pip install -r requirements.txt
```

## Uso

```python
from ts_compression.codec import encode_series, decode_series, compression_ratio

pontos = [(1700000000 + i * 60, 20 + (i % 3)) for i in range(1000)]
comprimido = encode_series(pontos)
original = decode_series(comprimido)
assert original == pontos

print(compression_ratio(pontos))  # muito menor que 1.0
```

## Testes

```powershell
pytest -v
```

10 testes cobrindo round-trip de varint/zigzag, series vazias, de um
ponto, com intervalos regulares e irregulares, valores negativos, taxa de
compressao em series regulares e deteccao de stream corrompido.

## Limitacoes conhecidas

- Trabalha apenas com valores inteiros (metricas reais com casas
  decimais precisariam ser escaladas para inteiros antes da codificacao,
  ou usar uma variante com XOR de bits de ponto flutuante, como no
  Gorilla original).
- Nao suporta compressao incremental/streaming (codifica a serie inteira
  de uma vez); um banco de series temporais real acumularia pontos em
  blocos e os comprimiria em lote periodicamente.

## Licenca

MIT
