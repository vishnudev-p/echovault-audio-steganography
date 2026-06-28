from app.stego_algorithms.lsb import LSBAudioStego
from app.stego_algorithms.phase_coding import PhaseEncodingAudioStego

ALGORITHMS = {
    "lsb": LSBAudioStego,
    "phase": PhaseEncodingAudioStego,
}


def get_algorithm(key: str):
    cls = ALGORITHMS.get(key)
    if cls is None:
        raise ValueError(f"Unknown algorithm '{key}'.")
    return cls()
