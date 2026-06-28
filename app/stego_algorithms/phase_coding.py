import numpy as np
from scipy.io import wavfile

from app.stego_algorithms.base import AudioStego

# Phase coding always works on a fixed-size header block, so the maximum
# message length is a constant rather than something that depends on file
# size. This mirrors the original Tkinter implementation
# (AudioStegnographyAlgo/PhaseEncodingAudioStego.py), padded with '~'.
HEADER_LENGTH = 100
PAD_CHAR = "~"


class PhaseEncodingAudioStego(AudioStego):
    """Hides data in the phase of the first audio block using an FFT.

    Phase coding is harder to detect by ear than LSB, but it can only hide
    a small, fixed amount of text (ASCII only) because the whole message
    has to fit in one frequency block.
    """

    def capacity_chars(self, audio_path):
        return HEADER_LENGTH - 1  # leave room for at least one pad char

    def _load(self, audio_path):
        rate, data = wavfile.read(audio_path)
        return rate, data.copy()

    def encode_audio(self, audio_path, message, output_path):
        if len(message) > self.capacity_chars(audio_path):
            raise ValueError(
                f"Message is too long for Phase Coding. Max {self.capacity_chars(audio_path)} characters."
            )
        if not all(ord(c) < 256 for c in message):
            raise ValueError("Phase Coding only supports plain text (no emoji or special unicode characters).")

        rate, audio_data = self._load(audio_path)
        message = message.ljust(HEADER_LENGTH, PAD_CHAR)

        text_length = 8 * len(message)
        block_length = int(2 * 2 ** np.ceil(np.log2(2 * text_length)))
        block_number = int(np.ceil(audio_data.shape[0] / block_length))

        if audio_data.ndim == 1:
            audio_data.resize(block_number * block_length, refcheck=False)
            audio_data = audio_data[np.newaxis]
        else:
            audio_data.resize((block_number * block_length, audio_data.shape[1]), refcheck=False)
            audio_data = audio_data.T

        blocks = audio_data[0].reshape((block_number, block_length))
        blocks = np.fft.fft(blocks)

        magnitudes = np.abs(blocks)
        phases = np.angle(blocks)
        phase_diffs = np.diff(phases, axis=0)

        text_bits = np.ravel([[int(bit) for bit in format(ord(ch), "08b")] for ch in message])
        text_in_pi = text_bits.copy().astype(float)
        text_in_pi[text_in_pi == 0] = -1
        text_in_pi = text_in_pi * -np.pi / 2

        block_mid = block_length // 2
        phases[0, block_mid - text_length: block_mid] = text_in_pi
        phases[0, block_mid + 1: block_mid + 1 + text_length] = -text_in_pi[::-1]

        for i in range(1, len(phases)):
            phases[i] = phases[i - 1] + phase_diffs[i - 1]

        blocks = magnitudes * np.exp(1j * phases)
        blocks = np.fft.ifft(blocks).real
        audio_data[0] = blocks.ravel().astype(np.int16)

        wavfile.write(output_path, rate, audio_data.T)
        return output_path

    def decode_audio(self, audio_path):
        _, audio_data = self._load(audio_path)

        text_length = 8 * HEADER_LENGTH
        block_length = 2 * int(2 ** np.ceil(np.log2(2 * text_length)))
        block_mid = block_length // 2

        if audio_data.shape[0] < block_length:
            raise ValueError("This file is too short to contain a Phase Coding message.")

        if audio_data.ndim == 1:
            secret_block = audio_data[:block_length]
        else:
            secret_block = audio_data[:block_length, 0]

        secret_phases = np.angle(np.fft.fft(secret_block))[block_mid - text_length: block_mid]
        secret_bits = (secret_phases < 0).astype(np.int8)

        char_codes = secret_bits.reshape((-1, 8)).dot(1 << np.arange(7, -1, -1))
        message = "".join(chr(code) for code in char_codes)
        message = message.replace(PAD_CHAR, "")

        if not message:
            raise ValueError(
                "No hidden message was found in this file. "
                "Double check the file and make sure 'Phase Coding' is the correct algorithm."
            )
        return message
