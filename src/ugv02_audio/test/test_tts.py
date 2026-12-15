import threading

from ugv02_audio.tts import Speaker, run_pipeline, tts_commands


def test_commands_read_text_on_stdin():
    espeak, aplay = tts_commands('en', 140.0, 130, 'plughw:ArrayUAC10,0')
    assert espeak[:3] == ['espeak-ng', '--stdin', '--stdout']
    assert '-s' in espeak and espeak[espeak.index('-s') + 1] == '140'
    assert aplay == ['aplay', '-q', '-D', 'plughw:ArrayUAC10,0']


def test_speaker_speaks_in_order_and_reports_errors():
    spoken, errors, done = [], [], threading.Event()

    def runner(text):
        spoken.append(text)
        if len(spoken) == 3:
            done.set()
        return 'boom' if text == 'b' else None

    s = Speaker(runner, on_error=errors.append, max_queue=5)
    for t in ('a', 'b', 'c'):
        assert s.say(t)
    assert done.wait(5)
    s.close(timeout=5)
    assert spoken == ['a', 'b', 'c']
    assert errors == ['boom']


def test_speaker_rejects_empty_and_full():
    gate = threading.Event()
    s = Speaker(lambda text: gate.wait(5) and None, max_queue=1, max_chars=4)
    assert not s.say('   ')
    assert s.say('first')       # taken by the worker, which blocks on the gate
    for _ in range(100):        # wait until the worker has dequeued it
        if s.queue.empty():
            break
        threading.Event().wait(0.01)
    assert s.say('second')      # fills the one-slot queue
    assert not s.say('third')   # full: dropped
    gate.set()
    s.close(timeout=5)


def test_runner_exception_keeps_worker_alive():
    errors, done = [], threading.Event()

    def runner(text):
        if text == 'bad':
            raise RuntimeError('x')
        done.set()

    s = Speaker(runner, on_error=errors.append)
    s.say('bad')
    s.say('good')
    assert done.wait(5)
    s.close(timeout=5)
    assert errors == ["RuntimeError('x',)"] or errors == ["RuntimeError('x')"]


def test_run_pipeline_with_stand_in_commands():
    # 'cat' stands in for espeak-ng (stdin -> stdout), and for aplay as the sink
    assert run_pipeline('hello', ['cat'], ['cat']) is None
    assert run_pipeline('hello', ['cat'], ['false']).startswith('false exited')  # aplay first
    err = run_pipeline('hello', ['cat'], ['sleep', '5'], timeout=0.5)
    assert 'killed' in err
    assert run_pipeline('hello', ['no-such-binary-xyz'], ['cat']).startswith('no-such')
