"""gunicorn settings for the bot image (`gunicorn -c gunicorn.conf.py run:app`).

One worker on purpose: the speech models take about 2 GiB once loaded and each
worker would hold its own copy. Threads give the concurrency Flask's development server gave with
threaded=True. With the gthread worker a long request (a voice note being
transcribed) does not trip the timeout: the worker keeps reporting alive.
"""

import os

bind = f"0.0.0.0:{os.getenv('PORT', '8000')}"
workers = 1
worker_class = "gthread"
threads = int(os.getenv("GUNICORN_THREADS", "16"))
timeout = 120
graceful_timeout = 30
# Never preload: a thread started while importing run.py would stay in the
# master and not survive the fork.
preload_app = False
accesslog = None
errorlog = "-"
loglevel = os.getenv("GUNICORN_LOG_LEVEL", "info")


def post_worker_init(worker):
    from run import start_speech_warmup

    start_speech_warmup()
