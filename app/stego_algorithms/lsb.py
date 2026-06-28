import wave

from app.stego_algorithms.base import AudioStego

TERMINATOR = b"###"  # marks the end of the hidden message inside the bitstream


class LSBAudioStego(AudioStego):
    """Hides data in the least significant bit of every audio sample.

    This is a cleaned-up, byte-safe version of the algorithm from the
    original Tkinter project (AudioStegnographyAlgo/LSBAudioStego.py).
    The original worked on one ASCII character at a time; this version
    works on raw UTF-8 bytes, so accented letters, emoji, and other
    languages survive encode/decode correctly.
    """

    def _read_frames(self, audio_path):
        with wave.open(audio_path, "rb") as audio:
            params = audio.getparams()
            frames = bytearray(audio.readframes(audio.getnframes()))
        return params, frames

    def capacity_chars(self, audio_path):
        _, frames = self._read_frames(audio_path)
        usable_bytes = len(frames) // 8
        return max(0, usable_bytes - len(TERMINATOR))

    def encode_audio(self, audio_path, message, output_path):
        params, frames = self._read_frames(audio_path)
        payload = message.encode("utf-8") + TERMINATOR

        needed_bits = len(payload) * 8
        if needed_bits > len(frames):
            raise ValueError(
                "Message is too long for this audio file. "
                f"This file can hide about {self.capacity_chars(audio_path)} characters."
            )

        bit_index = 0
        for byte_val in payload:
            for shift in range(7, -1, -1):
                bit = (byte_val >> shift) & 1
                frames[bit_index] = (frames[bit_index] & 0xFE) | bit
                bit_index += 1

        with wave.open(output_path, "wb") as out_audio:
            out_audio.setparams(params)
            out_audio.writeframes(bytes(frames))

        return output_path

    def decode_audio(self, audio_path):
        _, frames = self._read_frames(audio_path)

        collected = bytearray()
        current_byte = 0
        bits_in_byte = 0

        for sample in frames:
            bit = sample & 1
            current_byte = (current_byte << 1) | bit
            bits_in_byte += 1

            if bits_in_byte == 8:
                collected.append(current_byte)
                current_byte = 0
                bits_in_byte = 0

                if len(collected) >= len(TERMINATOR) and bytes(collected[-len(TERMINATOR):]) == TERMINATOR:
                    hidden_bytes = bytes(collected[: -len(TERMINATOR)])
                    return hidden_bytes.decode("utf-8", errors="replace")

        raise ValueError(
            "No hidden message was found in this file. "
            "Double check the file and make sure 'Least Significant Bit' is the correct algorithm."
        )
