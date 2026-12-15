"""Text-to-speech through espeak-ng and aplay (no ROS).

espeak-ng reads the text on stdin (so text starting with '-' can't be taken
as an option) and writes a WAV to stdout; aplay plays it on an ALSA device.
With plughw:ArrayUAC10,0, ALSA converts espeak's 22 kHz mono to the
ReSpeaker's 16 kHz stereo, and the board's echo canceller gets the speech as
its playback reference.

Sentences are queued and spoken one at a time by a worker thread, so a ROS
callback never blocks while the speaker talks. Python 3.6 compatible.
"""
import queue
import subprocess
import threading


def tts_commands(voice, speed, amplitude, device):
    """The two commands of the espeak-ng | aplay pipeline."""
    espeak = ['espeak-ng', '--stdin', '--stdout',
              '-v', str(voice), '-s', str(int(speed)), '-a', str(int(amplitude))]
    aplay = ['aplay', '-q', '-D', str(device)]
    return espeak, aplay


def _timeout_for(text):
    """Generous playback limit: ~5 chars/s is very slow speech, plus start-up."""
    return 10.0 + len(text) / 5.0


def run_pipeline(text, espeak_cmd, aplay_cmd, timeout=None):
    """Speak text; return None on success or an error string.

    aplay's error is reported first: when aplay fails (device missing or
    busy), espeak-ng then dies of SIGPIPE, and its exit code says nothing.
    Both processes are killed if playback takes longer than timeout seconds.
    """
    timeout = _timeout_for(text) if timeout is None else timeout
    try:
        espeak = subprocess.Popen(espeak_cmd, stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except OSError as e:
        return '%s: %s' % (espeak_cmd[0], e)
    try:
        aplay = subprocess.Popen(aplay_cmd, stdin=espeak.stdout,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    except OSError as e:
        espeak.kill()
        espeak.communicate()
        return '%s: %s' % (aplay_cmd[0], e)
    espeak.stdout.close()  # aplay owns the read end now
    try:
        espeak.stdin.write(text.encode('utf-8'))  # short text: fits the pipe buffer
    except BrokenPipeError:
        pass  # espeak died early; its exit code tells us why
    finally:
        try:
            espeak.stdin.close()
        except BrokenPipeError:
            pass
    try:
        _, aplay_err = aplay.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        aplay.kill()
        espeak.kill()
        aplay.wait()
        espeak.wait()
        espeak.stderr.close()
        aplay.stderr.close()
        return 'speech did not finish within %.0f s; killed %s and %s' % (
            timeout, espeak_cmd[0], aplay_cmd[0])
    # stdin is already closed, so read stderr directly (communicate would flush stdin).
    try:
        espeak.wait(timeout=5.0)  # aplay is done, so espeak has finished or got SIGPIPE
    except subprocess.TimeoutExpired:
        espeak.kill()
        espeak.wait()
    espeak_err = espeak.stderr.read()
    espeak.stderr.close()
    if aplay.returncode != 0:
        msg = aplay_err.decode('utf-8', 'replace').strip()
        return '%s exited %d: %s' % (aplay_cmd[0], aplay.returncode, msg)
    if espeak.returncode != 0:
        msg = espeak_err.decode('utf-8', 'replace').strip()
        return '%s exited %d: %s' % (espeak_cmd[0], espeak.returncode, msg)
    return None


class Speaker(object):
    """Queue of sentences spoken in order by one background thread.

    runner(text) speaks one sentence and returns None or an error string;
    on_error(msg) is called with errors. Both are injectable for tests.
    """

    def __init__(self, runner, on_error=None, max_queue=5, max_chars=500):
        self.runner = runner
        self.on_error = on_error or (lambda msg: None)
        self.max_chars = max_chars
        self.queue = queue.Queue(maxsize=max(1, int(max_queue)))  # 0 would mean unlimited
        self.thread = threading.Thread(target=self._work, daemon=True)
        self.thread.start()

    def say(self, text):
        """Queue text. Returns False if it was empty or the queue is full."""
        text = (text or '').strip()[:self.max_chars]
        if not text:
            return False
        try:
            self.queue.put_nowait(text)
        except queue.Full:
            return False
        return True

    def close(self, timeout=None):
        """Stop after the sentence being spoken; drop the rest."""
        while True:
            try:
                self.queue.get_nowait()
            except queue.Empty:
                break
        self.queue.put(None)
        self.thread.join(timeout)

    def _work(self):
        while True:
            text = self.queue.get()
            if text is None:
                return
            try:
                err = self.runner(text)
            except Exception as e:  # keep the worker alive whatever happens
                err = repr(e)
            if err:
                self.on_error(err)
