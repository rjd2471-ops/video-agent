# AI Video Assistant

Paste a YouTube link or a file path, get a transcript and summary, then ask questions about the video.

![App screenshot](assets/screenshot.webp)

## What it does
- Creates a title, transcript and summary
- Finds action items, key decisions and open questions
- Answers questions about the content


## Live Link :-- https://video-agent-2471.streamlit.app/
## How it works
```mermaid
flowchart LR
    A[Video link or file] --> B[Extract audio]
    B --> C[Transcribe with Whisper]
    C --> D[Summarise and extract with Gemini]
    C --> E[Store embeddings in Chroma]
    E --> F[Answer questions]
```

## Tech stack
Python, Streamlit, LangChain, Gemini, Whisper, Chroma, Hugging Face embeddings, yt-dlp, pydub

## Run locally
Install FFmpeg, then:
```bash
pip install -r requirements.txt
streamlit run app.py
```
Add `GOOGLE_API_KEY=your_key` to a `.env` file.

## Limitations
Processing can take a few minutes, and transcripts and answers may contain mistakes.
YouTube may block downloads on the hosted version. Upload a file instead, or run the app locally.
