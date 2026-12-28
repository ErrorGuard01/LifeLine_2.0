import logging
import os
from typing import Dict, Any

logger = logging.getLogger("lifeline.speech")


class SpeechTranscriber:
    """Whisper Speech-to-Text Transcriber for citizen voice emergency reports.

    Never fabricates fake disaster transcripts when Whisper weights are unavailable.
    """

    def __init__(self):
        self._model = None
        self._is_loaded = False

    def load_model(self):
        if not self._is_loaded:
            try:
                import whisper
                self._model = whisper.load_model("tiny")
                self._is_loaded = True
                logger.info("OpenAI Whisper tiny model loaded successfully.")
            except Exception as exc:
                logger.warning(f"Whisper model unavailable ({exc}). Audio transcription disabled safely.")
                self._model = None
                self._is_loaded = False

    def transcribe_audio(self, audio_path: str) -> Dict[str, Any]:
        """Transcribe an audio file if Whisper is loaded; never fabricate fake emergency text."""
        if not audio_path or not os.path.exists(audio_path):
            return {
                "success": False,
                "text": "",
                "language": "unknown",
                "confidence": 0.0,
                "engine": "none",
            }

        if os.path.getsize(audio_path) < 100:
            return {
                "success": False,
                "text": "",
                "language": "unknown",
                "confidence": 0.0,
                "engine": "empty-audio",
                "message": "Audio file is empty or too short to transcribe.",
            }

        if self._model is not None:
            try:
                result = self._model.transcribe(audio_path)
                text = (result.get("text") or "").strip()
                return {
                    "success": bool(text),
                    "text": text,
                    "language": result.get("language", "en"),
                    "confidence": 0.90 if text else 0.0,
                    "engine": "whisper-tiny",
                }
            except Exception as exc:
                logger.error(f"Whisper transcription error: {exc}")

        return {
            "success": False,
            "text": "",
            "language": "unknown",
            "confidence": 0.0,
            "engine": "unavailable",
            "message": "Whisper STT weights not loaded; report processed without audio transcript.",
        }


speech_transcriber = SpeechTranscriber()
