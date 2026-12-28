import whisper
import os

WHISPER_MODEL = os.getenv("WHISPER_MODEL","small")

_model = None

def load_model() : #This is used to load the model.

    global _model

    if _model is None:
        _model = whisper.load_model(WHISPER_MODEL)

    return _model


def transcribe_chunk(chunk_path : str,translate : bool = False):

    model = load_model()

    task = "translate" if translate else "transcribe"

    result = model.transcribe(chunk_path,task = task)

    return result["text"]


def transcribe_all(chunks :list,translate : bool = False):

    full_transcript = ""

    for chunk in chunks:

        text = transcribe_chunk(chunk,translate= translate)

        full_transcript += text + "  "

    return full_transcript

    