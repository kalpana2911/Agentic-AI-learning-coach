"""Voice Engine Tools for AI Mock Interviewer.

Provides Text-to-Speech (TTS) audio synthesis for realistic interviewer voice-over
and Speech-to-Text (STT) audio transcription for oral candidate responses.
"""
import io
import os
import re
import hashlib
from typing import Optional, Dict, Tuple
from functools import lru_cache

try:
    from gtts import gTTS
    GTTS_AVAILABLE = True
except ImportError:
    GTTS_AVAILABLE = False

try:
    import speech_recognition as sr
    SR_AVAILABLE = True
except ImportError:
    SR_AVAILABLE = False

try:
    import soundfile as sf
    import numpy as np
    SF_AVAILABLE = True
except ImportError:
    SF_AVAILABLE = False


# In-memory LRU cache dictionary for generated audio bytes (hash -> bytes)
_AUDIO_CACHE: Dict[str, bytes] = {}


def _get_text_hash(text: str) -> str:
    """Return a deterministic MD5 hash for audio caching."""
    return hashlib.md5(text.strip().encode("utf-8")).hexdigest()


def generate_interviewer_speech(
    text: str,
    lang: str = "en",
    tld: str = "com",
    use_cache: bool = True,
) -> Optional[bytes]:
    """
    Generate natural spoken audio (MP3 format) for interviewer questions or remarks.

    Args:
        text: The text to be spoken by the AI interviewer.
        lang: Language code (default 'en').
        tld: Top-level domain for accent (e.g. 'com' for US English, 'co.uk' for British).
        use_cache: Whether to use in-memory audio caching.

    Returns:
        MP3 audio bytes or None if TTS is unavailable or errors out.
    """
    if not text or not text.strip() or not GTTS_AVAILABLE:
        return None

    clean_text = text.strip()
    # Remove markdown formatting like bold, italics, bullets, code fences for cleaner speech
    clean_text = re.sub(r"[*_#`>]", "", clean_text)
    clean_text = re.sub(r"https?://\S+", "", clean_text)
    clean_text = re.sub(r"\s+", " ", clean_text).strip()

    cache_key = _get_text_hash(f"{clean_text}_{lang}_{tld}")
    if use_cache and cache_key in _AUDIO_CACHE:
        return _AUDIO_CACHE[cache_key]

    try:
        tts = gTTS(text=clean_text, lang=lang, tld=tld, slow=False)
        fp = io.BytesIO()
        tts.write_to_fp(fp)
        fp.seek(0)
        audio_bytes = fp.read()

        if use_cache and audio_bytes:
            _AUDIO_CACHE[cache_key] = audio_bytes

        return audio_bytes
    except Exception:
        return None


def convert_audio_to_pcm16_wav(audio_bytes: bytes) -> Optional[io.BytesIO]:
    """
    Convert any arbitrary audio format (float32 WAV, WebM, FLAC, OGG, etc.)
    into a normalized 16-bit PCM 16kHz mono WAV buffer suitable for speech recognition.
    """
    if not audio_bytes or len(audio_bytes) < 100:
        return None

    # Method 1: Use soundfile (robust C library)
    if SF_AVAILABLE:
        try:
            data, sr_rate = sf.read(io.BytesIO(audio_bytes), dtype="int16")
            # If multi-channel, convert to mono
            if data.ndim > 1:
                data = data.mean(axis=1).astype(np.int16)

            wav_io = io.BytesIO()
            sf.write(wav_io, data, sr_rate, format="WAV", subtype="PCM_16")
            wav_io.seek(0)
            return wav_io
        except Exception:
            pass

    # Method 2: Use pydub fallback
    try:
        from pydub import AudioSegment
        audio_segment = AudioSegment.from_file(io.BytesIO(audio_bytes))
        audio_segment = audio_segment.set_frame_rate(16000).set_channels(1).set_sample_width(2)
        wav_io = io.BytesIO()
        audio_segment.export(wav_io, format="wav")
        wav_io.seek(0)
        return wav_io
    except Exception:
        pass

    # Method 3: Return raw as BytesIO if already valid standard WAV
    return io.BytesIO(audio_bytes)


def transcribe_candidate_audio(
    audio_bytes: bytes,
    language: str = "en-US",
) -> str:
    """
    Transcribe recorded oral candidate audio into text using multi-stage normalization.

    Supports WAV, WebM, and arbitrary microphone audio buffers from Streamlit's `st.audio_input`.

    Args:
        audio_bytes: Raw audio bytes.
        language: BCP-47 language tag (default 'en-US').

    Returns:
        Transcribed string or empty string on error / silence.
    """
    if not audio_bytes or len(audio_bytes) < 100 or not SR_AVAILABLE:
        return ""

    pcm_wav = convert_audio_to_pcm16_wav(audio_bytes)
    if not pcm_wav:
        return ""

    try:
        r = sr.Recognizer()
        r.energy_threshold = 200
        r.dynamic_energy_threshold = True

        with sr.AudioFile(pcm_wav) as source:
            audio_data = r.record(source)
            text = r.recognize_google(audio_data, language=language)
            return text.strip()
    except sr.UnknownValueError:
        # Audio was unintelligible or silence
        return ""
    except sr.RequestError:
        # Network unreachable for Google Speech API
        return ""
    except Exception:
        return ""


_INTERVIEWER_IMG_B64: Optional[str] = None


def get_interviewer_image_b64() -> Optional[str]:
    """Retrieve base64-encoded string of the AI interviewer image asset."""
    global _INTERVIEWER_IMG_B64
    if _INTERVIEWER_IMG_B64 is not None:
        return _INTERVIEWER_IMG_B64

    # Search in potential asset locations (prefer optimized thumbnail for UI performance)
    candidate_paths = [
        os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "ai_interviewer_thumb.png"),
        os.path.join("assets", "ai_interviewer_thumb.png"),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "assets", "ai_interviewer_thumb.png")),
        os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "ai_interviewer.png"),
        os.path.join("assets", "ai_interviewer.png"),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "assets", "ai_interviewer.png")),
    ]
    for path in candidate_paths:
        if os.path.exists(path):
            try:
                import base64
                with open(path, "rb") as f:
                    _INTERVIEWER_IMG_B64 = base64.b64encode(f.read()).decode("utf-8")
                    return _INTERVIEWER_IMG_B64
            except Exception:
                pass
    return None


def generate_voice_avatar_html(
    interviewer_name: str = "Senior Technical Hiring Lead",
    role_title: str = "Staff AI & Data Architect",
    is_speaking: bool = True,
    theme: str = "dark",
) -> str:
    """
    Generate an interactive animated avatar card with pulsing soundwaves
    and the realistic AI interviewer portrait, adapting to dark or light theme.
    """
    is_light = "light" in str(theme).lower()

    card_bg = "linear-gradient(135deg, #ffffff 0%, #f1f5f9 100%)" if is_light else "linear-gradient(135deg, #1e293b 0%, #0f172a 100%)"
    card_border = "#2563eb" if is_light else "#3b82f6"
    card_shadow = "0 8px 24px rgba(37, 99, 235, 0.12)" if is_light else "0 8px 24px rgba(0,0,0,0.35)"
    name_color = "#0f172a" if is_light else "#f8fafc"
    role_color = "#475569" if is_light else "#94a3b8"
    avatar_border = "#2563eb" if is_light else "#3b82f6"
    avatar_shadow = "0 0 16px rgba(37, 99, 235, 0.35)" if is_light else "0 0 16px rgba(59, 130, 246, 0.6)"
    badge_bg = "#059669" if is_light else "#10b981"
    badge_shadow = "0 0 8px rgba(5, 150, 105, 0.4)" if is_light else "0 0 8px rgba(16, 185, 129, 0.5)"
    wave1 = "#2563eb" if is_light else "#3b82f6"
    wave2 = "#3b82f6" if is_light else "#60a5fa"
    wave3 = "#60a5fa" if is_light else "#93c5fd"

    img_b64 = get_interviewer_image_b64()
    if img_b64:
        avatar_elem = (
            f'<div style="position: relative; width: 62px; height: 62px; border-radius: 50%; overflow: hidden; border: 2.5px solid {avatar_border}; box-shadow: {avatar_shadow}; flex-shrink: 0;">'
            f'<img src="data:image/png;base64,{img_b64}" style="width: 100%; height: 100%; object-fit: cover;" alt="AI Interviewer" />'
            f'<div style="position: absolute; bottom: 0; right: 0; width: 14px; height: 14px; background: {badge_bg}; border: 2px solid #0f172a; border-radius: 50%;"></div>'
            f'</div>'
        )
    else:
        avatar_elem = (
            '<div style="position: relative; width: 54px; height: 54px; border-radius: 50%; background: linear-gradient(135deg, #3b82f6, #8b5cf6); display: flex; align-items: center; justify-content: center; font-size: 26px; box-shadow: 0 0 15px rgba(59, 130, 246, 0.5); flex-shrink: 0;">'
            '🎙️'
            '</div>'
        )

    html = (
        f'<div style="background: {card_bg}; border: 1.5px solid {card_border}; border-radius: 14px; padding: 16px 22px; display: flex; align-items: center; justify-content: space-between; margin-bottom: 20px; box-shadow: {card_shadow};">'
        f'<div style="display: flex; align-items: center; gap: 16px;">'
        f'{avatar_elem}'
        f'<div>'
        f'<div style="font-weight: 700; color: {name_color}; font-size: 1.12rem; display: flex; align-items: center; gap: 10px;">'
        f'{interviewer_name}'
        f'<span style="background: {badge_bg}; color: white; font-size: 0.72rem; padding: 3px 10px; border-radius: 14px; font-weight: 700; letter-spacing: 0.5px; box-shadow: {badge_shadow};">ACTIVE VOICE</span>'
        f'</div>'
        f'<div style="color: {role_color}; font-size: 0.88rem; margin-top: 2px;">{role_title} • Conversational Technical Interview</div>'
        f'</div>'
        f'</div>'
        f'<div style="display: flex; align-items: center; gap: 4px; height: 32px; padding: 0 10px;">'
        f'<div style="width: 4px; height: 18px; background: {wave1}; border-radius: 2px; animation: bounce 1s infinite ease-in-out;"></div>'
        f'<div style="width: 4px; height: 28px; background: {wave2}; border-radius: 2px; animation: bounce 1s infinite ease-in-out 0.2s;"></div>'
        f'<div style="width: 4px; height: 14px; background: {wave3}; border-radius: 2px; animation: bounce 1s infinite ease-in-out 0.4s;"></div>'
        f'<div style="width: 4px; height: 26px; background: {wave2}; border-radius: 2px; animation: bounce 1s infinite ease-in-out 0.1s;"></div>'
        f'<div style="width: 4px; height: 16px; background: {wave1}; border-radius: 2px; animation: bounce 1s infinite ease-in-out 0.3s;"></div>'
        f'</div>'
        f'</div>'
        f'<style>'
        f'@keyframes bounce {{'
        f'    0%, 100% {{ transform: scaleY(0.35); }}'
        f'    50% {{ transform: scaleY(1.0); }}'
        f'}}'
        f'</style>'
    )
    return html

