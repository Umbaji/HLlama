import logging
import os
import threading

from dotenv import load_dotenv


load_dotenv()

from app import create_app
from app.utils.whatsapp_utils import warm_speech_models


app = create_app()



def start_speech_warmup() -> None:
    """Loads the speech models in the background so the process starts serving
    immediately while Whisper and VITS come up. The first voice note used to
    pay this cost on the request path. Called by `python run.py` and by the
    gunicorn worker hook (gunicorn.conf.py)."""
    if os.getenv("WARM_SPEECH_MODELS", "true").lower() not in ("0", "false", "no"):
        threading.Thread(target=warm_speech_models, daemon=True).start()


if __name__ == "__main__":
    # Local development only: the image serves `run:app` with gunicorn
    # (gunicorn.conf.py), never with Flask's development server. Listens on
    # loopback unless BOT_DEV_HOST says otherwise (0.0.0.0 inside a dev
    # container, so the published port reaches it).
    start_speech_warmup()
    logging.info("Flask app started")
    app.run(
        host=os.getenv("BOT_DEV_HOST", "127.0.0.1"), port=8000, threaded=True
    )
