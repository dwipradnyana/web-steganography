"""F3 embedding with a password and an embedding order found by Simulated Annealing.

The AC coefficients are split into 16 groups: 8 frequency ranges for luminance
and the same 8 for chrominance. Inside a group the password decides the order.
Simulated Annealing searches the order of the groups that changes the image the
least. That order is stored in the image, so only the password is needed to
extract the message.

Layout:
    header   group order (16 x 4 bits), payload length (32 bits)
    payload  nonce (12 bytes), message encrypted with AES-256-GCM, tag (16 bytes)
"""
import hashlib
import math
import os
import random
from typing import NamedTuple

import numpy as np
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from B import ZAGZIG
from jpeg_decoder import jpegDecoder
from jsteg_f3 import MessageTooLong

GROUPS = 16
HEADER_BYTES = 12
NONCE_BYTES = 12
TAG_BYTES = 16
OVERHEAD_BYTES = HEADER_BYTES + NONCE_BYTES + TAG_BYTES

# One MCU holds 4 Y blocks, 1 Cb block and 1 Cr block (4:2:0 subsampling).
MCU_BLOCKS = 6
MCU_COEFFS = MCU_BLOCKS * 64

RESTARTS = 3
ITERATIONS = 500
START_TEMPERATURE = 0.3  # relative to the best MSE so far
COOLING = 0.985


class MessageNotFound(ValueError):
    """Wrong password, or an image without a message."""


class Annealing(NamedTuple):
    order: list
    start_mse: float  # estimated MSE of the random order it started from
    mse: float  # estimated MSE of `order`


def derive_keys(password):
    # The salt is fixed because the password must be enough to find the header.
    key = hashlib.scrypt(password.encode('utf-8'), salt=b'web-steganography',
                         n=2 ** 14, r=8, p=1, dklen=64)
    return key[:32], key[32:]


def group_positions(count, key):
    """Return the positions of each group, in the secret order given by `key`."""
    row, column = np.divmod(np.arange(64), 8)
    luminance = np.minimum(row + column, 8) - 1  # -1 is the DC coefficient
    chrominance = np.where(luminance < 0, -1, luminance + 8)
    groups = np.tile([luminance] * 4 + [chrominance] * 2, (count // MCU_COEFFS, 1)).ravel()

    # A hash instead of a random generator: the order must never depend on the
    # Python or numpy version.
    keys = np.frombuffer(hashlib.shake_256(key).digest(4 * count), dtype='<u4')
    shuffled = np.argsort(keys, kind='stable')
    shuffled_groups = groups[shuffled]
    return [shuffled[shuffled_groups == group] for group in range(GROUPS)]


def change_costs(encoder):
    """Estimated MSE increase (RGB) of changing each coefficient by one."""
    luminance, chrominance = np.square(np.array(encoder.jpeg_encoder.quantum, dtype=float))
    # Squared YCbCr to RGB factors; a chroma coefficient covers four times the pixels.
    cb = 4 * (0.344 ** 2 + 1.772 ** 2) * chrominance
    cr = 4 * (1.402 ** 2 + 0.714 ** 2) * chrominance
    costs = np.array([3 * luminance] * 4 + [cb, cr])
    costs /= 3 * encoder.image.width * encoder.image.height
    return np.tile(costs, (len(encoder.cover_coeff) // MCU_COEFFS, 1)).ravel()


def to_bits(data):
    return np.unpackbits(np.frombuffer(data, dtype=np.uint8)).tolist()


def to_bytes(bits):
    return np.packbits(bits).tobytes()


def f3_embed(coeff, positions, bits):
    """Embed `bits` in place; return how many positions were used, or None if too few."""
    if not bits:
        return 0
    index = 0
    for used, position in enumerate(positions.tolist(), 1):
        value = int(coeff[position])
        if value == 0:
            continue
        if (value & 1) != bits[index]:
            value -= 1 if value > 0 else -1
            coeff[position] = value
            if value == 0:
                continue  # the receiver skips zeros, so the bit is embedded again
        index += 1
        if index == len(bits):
            return used
    return None


def drop_first(groups, count):
    """Remove the first `count` positions, which hold the header."""
    remaining = []
    for positions in groups:
        remaining.append(positions[count:])
        count = max(count - len(positions), 0)
    return remaining


def make_objective(coeff, groups, costs, bits):
    """Return a function that gives the estimated MSE of embedding in a group order."""
    values = [np.abs(coeff[positions]) for positions in groups]
    groups = [
        list(zip(value[value > 0].tolist(), costs[positions][value > 0].tolist()))
        for value, positions in zip(values, groups)]
    cache = {}

    def fill(group, start):
        cost, index = 0.0, start
        for value, change in groups[group]:
            if index == len(bits):
                break
            if (value & 1) != bits[index]:
                cost += change
                if value == 1:
                    continue
            index += 1
        return cost, index

    def objective(order):
        total, index = 0.0, 0
        for group in order:
            if index == len(bits):
                break
            # Orders with the same beginning share this work.
            if (group, index) not in cache:
                cache[group, index] = fill(group, index)
            cost, index = cache[group, index]
            total += cost
        return total if index == len(bits) else math.inf

    return objective


def anneal(objective, rng, on_step=lambda: None):
    current = rng.sample(range(GROUPS), GROUPS)
    current_mse = start_mse = objective(current)
    best, best_mse = current, current_mse
    temperature = START_TEMPERATURE
    for _ in range(ITERATIONS):
        i, j = rng.sample(range(GROUPS), 2)
        candidate = list(current)
        candidate[i], candidate[j] = candidate[j], candidate[i]
        mse = objective(candidate)
        if mse <= current_mse or (
                rng.random() < math.exp((current_mse - mse) / (temperature * best_mse))):
            current, current_mse = candidate, mse
            if mse < best_mse:
                best, best_mse = candidate, mse
        temperature *= COOLING
        on_step()
    return Annealing(best, start_mse, best_mse)


def capacity(encoder):
    """Estimate how many message bytes fit, by filling the image with random bits."""
    values = np.abs(encoder.cover_coeff.reshape(-1, 64)[:, 1:])
    rng = random.Random(0)
    bits, bit = 0, rng.getrandbits(1)
    for value in values[values > 0].tolist():
        if value > 1 or bit:
            bits += 1
            bit = rng.getrandbits(1)
    return max(bits // 8 - OVERHEAD_BYTES, 0)


def build_header(order, payload_length):
    packed = bytes(order[i] << 4 | order[i + 1] for i in range(0, GROUPS, 2))
    return to_bits(packed + payload_length.to_bytes(4, 'big'))


def embed(encoder, message, password, out, rng=None, on_progress=lambda done: None):
    """Write the stego JPEG to `out` and return the Annealing result.

    `on_progress` gets the finished share, from 0 to 1, of the search for an order.

    Pass a seeded `random.Random` as `rng` to repeat an experiment. The nonce
    stays random, so the results still differ slightly.
    """
    rng = rng or random.Random()
    order_key, cipher_key = derive_keys(password)
    cover = encoder.cover_coeff
    groups = group_positions(len(cover), order_key)
    costs = change_costs(encoder)

    nonce = os.urandom(NONCE_BYTES)
    payload = nonce + AESGCM(cipher_key).encrypt(nonce, message, None)
    bits = to_bits(payload)

    def embed_header(coeff, order):
        used = f3_embed(coeff, np.concatenate(groups), build_header(order, len(payload)))
        if used is None:
            raise too_long()
        return drop_first(groups, used)

    def too_long():
        return MessageTooLong(max(min(capacity(encoder), len(message) - 1), 0))

    # How much room the header takes depends slightly on the order it stores, so
    # the search uses a placeholder and the real header is embedded afterwards.
    coeff = cover.copy()
    payload_groups = embed_header(coeff, range(GROUPS))
    objective = make_objective(coeff, payload_groups, costs, bits)
    steps = 0

    def on_step():
        nonlocal steps
        steps += 1
        if steps % 50 == 0:
            on_progress(steps / (RESTARTS * ITERATIONS))

    on_progress(0)
    runs = [anneal(objective, rng, on_step) for _ in range(RESTARTS)]
    result = min(runs, key=lambda run: run.mse)

    coeff = cover.copy()
    payload_groups = embed_header(coeff, result.order)
    positions = np.concatenate([payload_groups[group] for group in result.order])
    if f3_embed(coeff, positions, bits) is None:
        raise too_long()

    encoder.write_coeff(coeff, out)
    return result


def extract(data, password):
    """Return the message (bytes) in the JPEG `data`, or raise MessageNotFound."""
    decoder = jpegDecoder(data)
    try:
        decoder.readHeads()
        decoder.readImage()
    except Exception as error:  # the decoder has no errors of its own
        raise MessageNotFound('The file is not a readable JPEG') from error
    if len(decoder.coeff) % MCU_COEFFS:
        raise MessageNotFound('The JPEG was not made by this application')

    # The decoder returns each block in zigzag order.
    coeff = np.array(decoder.coeff).reshape(-1, 64)[:, ZAGZIG].ravel()
    order_key, cipher_key = derive_keys(password)
    groups = group_positions(len(coeff), order_key)

    positions = np.concatenate(groups)
    used = np.flatnonzero(coeff[positions])[:HEADER_BYTES * 8]
    header = to_bytes(coeff[positions[used]] & 1)
    if len(header) < HEADER_BYTES:
        raise MessageNotFound('The image is too small to hold a message')
    order = [nibble for byte in header[:GROUPS // 2] for nibble in (byte >> 4, byte & 15)]
    length = int.from_bytes(header[GROUPS // 2:], 'big')
    if sorted(order) != list(range(GROUPS)):
        raise MessageNotFound('Wrong password or no message')

    payload_groups = drop_first(groups, int(used[-1]) + 1)
    values = coeff[np.concatenate([payload_groups[group] for group in order])]
    payload = to_bytes(values[values != 0][:length * 8] & 1)
    try:
        return AESGCM(cipher_key).decrypt(payload[:NONCE_BYTES], payload[NONCE_BYTES:], None)
    except (InvalidTag, ValueError) as error:
        raise MessageNotFound('Wrong password or damaged message') from error
