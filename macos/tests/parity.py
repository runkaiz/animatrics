"""Compare the built Mac worker with a running browser editor on localhost."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
APP = Path(os.environ.get('OUTPUT_DIR', ROOT / 'output')).resolve() / 'Animatrics.app/Contents'
ORIGIN = 'http://127.0.0.1:8766'


def request(worker, work, **packet):
    worker.stdin.write(json.dumps(packet).encode() + b'\n')
    worker.stdin.flush()
    for line in worker.stdout:
        if line.strip() == b'ANIMATRICS_READY':
            response = json.loads((work / 'reply.json').read_text())
            assert 'error' not in response, response
            return response
    raise RuntimeError('Mac worker exited before responding')


def compare(worker, work, meta):
    catalog = request(worker, work, action='start')
    for key, value in catalog.items():
        assert meta[key] == value, f'Different editor metadata for {key}'
    count = meta['baseCount']
    for variant in range(2 * count):
        for neck in (-1, 0, 1):
            doc = dict(male_anatomy=variant % count, show_genitals=1,
                       show_nipples=int(variant < count), neck=neck)
            query = Request(ORIGIN + '/evaluate', data=json.dumps(doc).encode(),
                            headers={'Origin': ORIGIN, 'X-Preview': meta['token'],
                                     'Content-Type': 'application/json'})
            with urlopen(query, timeout=15) as response:
                web = response.read()
            frame = request(worker, work, action='preview', document=doc)
            # Both contain packed XYZ float32 positions. The browser prepends
            # dimensions and appends joints, while the Mac app appends normals.
            size = 12 * frame['count']
            assert len(web) == 12 + size + 12 * meta['jointCount']
            assert web[12:12 + size] == (work / 'mesh').read_bytes()[:size], doc
    print('Control catalog and vertex positions match across all body variants and neck settings.')


if __name__ == '__main__':
    with urlopen(ORIGIN + '/meta', timeout=15) as response:
        metadata = json.load(response)
    with tempfile.TemporaryDirectory() as directory:
        command = [APP / 'Helpers/Blender.app/Contents/MacOS/Blender', '-b', '--factory-startup',
                   '-Y', '--offline-mode', '--python-exit-code', '1',
                   '-P', APP / 'Resources/native/worker.py', '--', directory]
        with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, cwd=directory) as process:
            try:
                compare(process, Path(directory), metadata)
            finally:
                process.stdin.close()
