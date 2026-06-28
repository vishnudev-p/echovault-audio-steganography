from abc import ABC, abstractmethod


class AudioStego(ABC):
    """Common contract every audio steganography algorithm must follow.

    Carried over from the original Tkinter project so the encoding/decoding
    logic stays identical between the desktop app and this web app.
    """

    @abstractmethod
    def encode_audio(self, audio_path: str, message: str, output_path: str) -> str:
        ...

    @abstractmethod
    def decode_audio(self, audio_path: str) -> str:
        ...

    @abstractmethod
    def capacity_chars(self, audio_path: str) -> int:
        """Maximum number of characters that can be hidden in this file."""
        ...
