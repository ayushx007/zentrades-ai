"""
Audio Transcription Module.
Uses OpenAI Whisper (local, zero-cost) to transcribe audio files
from demo/onboarding calls into text transcripts.
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path


def transcribe_audio(
    audio_path: str,
    output_path: str = None,
    model_size: str = "base",
    language: str = "en",
    include_timestamps: bool = True,
    chat_log_path: str = None,
) -> str:
    """
    Transcribe an audio file using OpenAI Whisper.

    Args:
        audio_path: Path to audio file (.m4a, .mp4, .wav, .mp3, etc.)
        output_path: Path for output transcript .txt file (auto-generated if None)
        model_size: Whisper model size (tiny, base, small, medium, large)
        language: Language code (default: en)
        include_timestamps: Whether to prepend timestamps to segments
        chat_log_path: Optional path to Zoom chat.txt to append as context

    Returns:
        Path to the generated transcript file
    """
    try:
        import whisper
    except ImportError:
        print("ERROR: openai-whisper is not installed.")
        print("Install it with: pip install openai-whisper")
        sys.exit(1)

    audio_path = os.path.abspath(audio_path)
    if not os.path.exists(audio_path):
        print(f"ERROR: Audio file not found: {audio_path}")
        sys.exit(1)

    # Auto-generate output path if not specified
    if output_path is None:
        audio_dir = os.path.dirname(audio_path)
        audio_stem = Path(audio_path).stem
        output_path = os.path.join(audio_dir, f"{audio_stem}_transcript.txt")

    print(f"Loading Whisper model: {model_size}")
    print(f"  (First run will download the model weights)")
    model = whisper.load_model(model_size)

    print(f"Transcribing: {audio_path}")
    print(f"  This may take several minutes depending on audio length and hardware...")

    result = model.transcribe(
        audio_path,
        language=language,
        verbose=False,
    )

    # Build transcript text
    lines = []
    lines.append(f"# Transcript: {os.path.basename(audio_path)}")
    lines.append(f"# Transcribed: {datetime.now(timezone.utc).isoformat()}")
    lines.append(f"# Model: whisper-{model_size}")
    lines.append(f"# Language: {result.get('language', language)}")
    lines.append("")

    if include_timestamps:
        for segment in result.get("segments", []):
            start = _format_timestamp(segment["start"])
            end = _format_timestamp(segment["end"])
            text = segment["text"].strip()
            lines.append(f"[{start} -> {end}]  {text}")
    else:
        # Plain text, paragraph-style
        lines.append(result.get("text", "").strip())

    # Append chat log context if available
    if chat_log_path and os.path.exists(chat_log_path):
        lines.append("")
        lines.append("=" * 60)
        lines.append("# ZOOM CHAT LOG (supplementary context)")
        lines.append("=" * 60)
        with open(chat_log_path, "r", encoding="utf-8") as f:
            chat_content = f.read().strip()
        lines.append(chat_content)

    transcript_text = "\n".join(lines)

    # Save transcript
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(transcript_text)

    # Also save metadata JSON
    meta_path = output_path.replace(".txt", "_meta.json")
    meta = {
        "source_audio": audio_path,
        "output_transcript": output_path,
        "model": model_size,
        "language": result.get("language", language),
        "segments_count": len(result.get("segments", [])),
        "duration_seconds": result.get("segments", [{}])[-1].get("end", 0) if result.get("segments") else 0,
        "transcribed_at": datetime.now(timezone.utc).isoformat(),
        "chat_log_included": chat_log_path is not None and os.path.exists(chat_log_path or ""),
    }
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)

    print(f"\nTranscription complete!")
    print(f"  Transcript: {output_path}")
    print(f"  Metadata:   {meta_path}")
    print(f"  Segments:   {meta['segments_count']}")
    print(f"  Duration:   {meta['duration_seconds']:.1f}s")

    return output_path


def _format_timestamp(seconds: float) -> str:
    """Convert seconds to HH:MM:SS.mmm format."""
    hrs = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = seconds % 60
    return f"{hrs:02d}:{mins:02d}:{secs:06.3f}"


def main():
    parser = argparse.ArgumentParser(
        description="Transcribe audio files using Whisper (zero-cost, local)"
    )
    parser.add_argument("audio", help="Path to audio file (.m4a, .mp4, .wav, etc.)")
    parser.add_argument("-o", "--output", help="Output transcript path (default: auto)")
    parser.add_argument(
        "-m", "--model",
        default="base",
        choices=["tiny", "base", "small", "medium", "large"],
        help="Whisper model size (default: base). Larger = more accurate but slower."
    )
    parser.add_argument(
        "--language", default="en",
        help="Language code (default: en)"
    )
    parser.add_argument(
        "--no-timestamps", action="store_true",
        help="Output plain text without timestamps"
    )
    parser.add_argument(
        "--chat-log",
        help="Path to Zoom chat.txt to append as supplementary context"
    )

    args = parser.parse_args()

    transcribe_audio(
        audio_path=args.audio,
        output_path=args.output,
        model_size=args.model,
        language=args.language,
        include_timestamps=not args.no_timestamps,
        chat_log_path=args.chat_log,
    )


if __name__ == "__main__":
    main()
