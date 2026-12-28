
import yt_dlp
from pydub import AudioSegment
import os


# ============================================================
# CONFIGURATION
# ============================================================

# Directory where downloaded and processed audio files are stored.
DOWNLOAD_DIR = "downloades"

# Create the directory if it does not already exist.
os.makedirs(DOWNLOAD_DIR, exist_ok=True)


# ============================================================
# 1. DOWNLOAD AUDIO FROM YOUTUBE
# ============================================================

def download_youtube_audio(url: str) -> str:
    """
    Download the best available audio from a YouTube URL
    and extract it into WAV format.

    Args:
        url: YouTube video URL.

    Returns:
        Path of the downloaded WAV file.
    """

    # Define the output filename using the YouTube video title.
    output_path = os.path.join(DOWNLOAD_DIR, "%(title)s.%(ext)s")

    # Configure yt-dlp download and audio extraction settings.
    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": output_path,

        # Extract audio and convert it into WAV format using FFmpeg.
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "wav",
                "preferredquality": "192",
            }
        ],

        # Suppress unnecessary download logs.
        "quiet": True,
    }

    # Initialize yt-dlp and download the audio.
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:

        # Extract video information and download its audio.
        info = ydl.extract_info(url, download=True)

        # Generate the expected WAV filename.
        filename = (
            ydl.prepare_filename(info)
            .replace(".webm", ".wav")
            .replace(".m4a", ".wav")
        )

    return filename


# ============================================================
# 2. CONVERT AUDIO INTO WAV FORMAT
# ============================================================

def convert_to_wav(input_path: str) -> str:
    """
    Convert an audio/video file into WAV format.

    Standardizes the audio into:
    - Mono channel (1 channel)
    - 16 kHz sample rate

    Args:
        input_path: Path of the input audio/video file.

    Returns:
        Path of the converted WAV file.
    """

    # Create the output filename by changing the extension.
    output_path = os.path.splitext(input_path)[0] + "_converted.wav"

    # Load the audio/video file.
    audio = AudioSegment.from_file(input_path)

    # Standardize audio:
    # 1. Convert stereo/multichannel audio into mono.
    # 2. Set the sample rate to 16,000 Hz (16 kHz).
    audio = audio.set_channels(1).set_frame_rate(16000)

    # Export the processed audio as a WAV file.
    audio.export(output_path, format="wav")

    return output_path


# ============================================================
# 3. SPLIT AUDIO INTO SMALLER CHUNKS
# ============================================================

def chunk_audio(wav_path: str, chunk_minutes: int = 10) -> list:
    """
    Split a WAV audio file into smaller chunks.

    Args:
        wav_path: Path of the WAV audio file.
        chunk_minutes: Duration of each chunk in minutes.

    Returns:
        List containing paths of all generated audio chunks.
    """

    # Load the WAV audio file.
    audio = AudioSegment.from_wav(wav_path)

    # Convert chunk duration from minutes into milliseconds.
    # AudioSegment uses milliseconds for slicing.
    chunk_ms = chunk_minutes * 60 * 1000

    # Store the paths of all generated chunks.
    chunks = []

    # Iterate over the audio file in fixed-duration intervals.
    for i, start in enumerate(range(0, len(audio), chunk_ms)):

        # Extract a portion of audio starting at 'start'.
        chunk = audio[start: start + chunk_ms]

        # Generate a unique filename for the current chunk.
        chunk_path = f"{wav_path}_chunk_{i}.wav"

        # Save the extracted audio segment as a WAV file.
        chunk.export(chunk_path, format="wav")

        # Add the generated chunk path to the list.
        chunks.append(chunk_path)

    return chunks


# ============================================================
# 4. PROCESS INPUT (YOUTUBE URL OR LOCAL AUDIO/VIDEO FILE)
# ============================================================

def process_input(source: str) -> list:
    """
    Process an audio source, whether it is a YouTube URL
    or a local audio/video file.

    Processing pipeline:
    1. Detect the input source.
    2. Download or convert the audio.
    3. Split the audio into smaller chunks.
    4. Return the chunk file paths.

    Args:
        source: YouTube URL or local file path.

    Returns:
        List of paths of the processed audio chunks.
    """

    # Check whether the input is a YouTube URL.
    if source.startswith("http://") or source.startswith("https://"):

        print("Detected YouTube URL. Downloading audio...")

        # Download YouTube audio and extract it as WAV.
        wav_path = download_youtube_audio(source)

    else:

        print("Detected local file. Converting to WAV...")

        # Convert the local audio/video file into WAV format.
        wav_path = convert_to_wav(source)

    # Split the standardized WAV audio into smaller chunks.
    print("Chunking audio...")
    chunks = chunk_audio(wav_path)

    # Display the total number of generated chunks.
    print(f"Audio ready — {len(chunks)} chunk(s) created.")

    return chunks
