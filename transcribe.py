"""Audio transcription using the Anthropic Claude API."""

import base64
import sys
from pathlib import Path

import anthropic

SUPPORTED_FORMATS = {
    ".wav": "audio/wav",
    ".mp3": "audio/mpeg",
    ".mp4": "audio/mp4",
    ".m4a": "audio/mp4",
    ".ogg": "audio/ogg",
    ".flac": "audio/flac",
    ".webm": "audio/webm",
}


def transcribe_audio(audio_path: str | Path) -> str:
    """Transcribe an audio file using Claude.

    Args:
        audio_path: Path to the audio file.

    Returns:
        The transcription text.
    """
    audio_path = Path(audio_path)

    if not audio_path.exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    suffix = audio_path.suffix.lower()
    if suffix not in SUPPORTED_FORMATS:
        raise ValueError(
            f"Unsupported format '{suffix}'. "
            f"Supported: {', '.join(SUPPORTED_FORMATS)}"
        )

    media_type = SUPPORTED_FORMATS[suffix]

    with open(audio_path, "rb") as f:
        audio_data = base64.standard_b64encode(f.read()).decode("utf-8")

    client = anthropic.Anthropic()

    message = client.messages.create(
        model="claude-opus-4-7",
        max_tokens=4096,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "audio",
                        "source": {
                            "type": "base64",
                            "media_type": media_type,
                            "data": audio_data,
                        },
                    },
                    {
                        "type": "text",
                        "text": "Please transcribe the audio. Provide only the transcription text, nothing else.",
                    },
                ],
            }
        ],
    )

    return message.content[0].text


def main() -> None:
    if len(sys.argv) < 2:
        print(f"Usage: python transcribe.py <audio_file>")
        print(f"Supported formats: {', '.join(SUPPORTED_FORMATS)}")
        sys.exit(1)

    audio_file = sys.argv[1]

    try:
        print(f"Transcribing {audio_file}...")
        transcription = transcribe_audio(audio_file)
        print("\nTranscription:")
        print(transcription)
    except (FileNotFoundError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except anthropic.APIError as e:
        print(f"API Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
