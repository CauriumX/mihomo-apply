"""Exercise real domain matching with local providers and reject-only outputs."""
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time

import yaml


def check(profile, kernel):
    doc = yaml.safe_load(Path(profile).read_text())
    cases = dict.fromkeys([
        'surrit.com',
        'fourhoi.com',
        'nineyu.com',
        'lk1.supremejav.com',
        'evsishere.xyz',
        'vvaassjjav.xyz',
        'luminscdn.xyz',
        '123av.com',
        'icdn.123av.me',
        'n3.1025cdn.sx',
        'n3.2024cdn.sx',
        'n3.2025cdn.sx',
        'n3.2026cdn.sx',
        'shorts.avtik.com',
        'c.surrit.com',
        'supjav.com',
        'jerkdolls.com',
        'www.jerkdolls.com',
        'theporndude.com',
        'www.theporndude.com',
        'netflav.com',
        'javtiful.com',
        'missav.ws',
        'www.missav.ws',
    ], 'Porn-Site')
    cases['control.invalid'] = 'Match'
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        for provider in doc['rule-providers'].values():
            asset = Path(provider.pop('url').split('/', 6)[-1])
            target = root / provider['path']
            target.parent.mkdir(exist_ok=True)
            target.write_bytes(asset.read_bytes())
            provider['type'] = 'file'
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        assert 'RULE-SET,Porn-Site,⚠R18' in doc['rules']
        config = {'port': port, 'allow-lan': False, 'mode': 'rule', 'log-level': 'debug',
                  'rule-providers': doc['rule-providers'],
                  'rules': [r for r in doc['rules'] if '-IP,' not in r],
                  'proxy-groups': [{'name': g['name'], 'type': 'select', 'proxies': ['REJECT']}
                                   for g in doc['proxy-groups']]}
        (root / 'config.yaml').write_text(json.dumps(config, ensure_ascii=False))
        with (root / 'log').open('w+') as log:
            proc = subprocess.Popen([kernel, '-d', folder], stdout=log, stderr=subprocess.STDOUT)
            try:
                for _ in range(200):
                    if proc.poll() is not None or "Initial configuration complete" in (root / "log").read_text():
                        break
                    time.sleep(.05)
                for host in ['warmup.invalid', *cases]:
                    for attempt in range(100):
                        try:
                            client = socket.create_connection(('127.0.0.1', port), timeout=2)
                            break
                        except ConnectionRefusedError:
                            if proc.poll() is not None or attempt == 99:
                                print((root / "log").read_text()[-500:])
                                raise
                            time.sleep(.05)
                    with client:
                        client.sendall(f'CONNECT {host}:443 HTTP/1.1\r\nHost: {host}:443\r\n\r\n'.encode())
                        for _ in range(40):
                            if f" {host}:443 match " in (root / "log").read_text():
                                break
                            time.sleep(.05)
            finally:
                proc.terminate()
                proc.wait(timeout=5)
                log.seek(0)
                lines = log.readlines()
            for host, name in cases.items():
                match = 'RuleSet(Porn-Site) using ⚠R18[REJECT]' if name == 'Porn-Site' else 'Match'
                assert any(f' {host}:443 match {match}' in line for line in lines), [line for line in lines if "match " in line]
                print(profile, host, match)


for profile in ['mihomo.yaml', 'mihomo-chain.yaml']:
    check(profile, sys.argv[1])
