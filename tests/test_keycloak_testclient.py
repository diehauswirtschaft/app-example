"""Sicherheitsgrenzen der CLI-Vorlage ohne Keycloak-Netzzugriff testen."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/keycloak-testclient.sh'
ARGS = ['dhw-demo-dev', 'https://127.0.0.1:8443', 'demo-role']
FAKE = '''
import json, os, sys
from pathlib import Path

args = sys.argv[1:]
verb, path = args[:2]
with Path(os.environ['FAKE_LOG']).open('a') as log:
    print(verb, path, file=log)
if verb == 'config':
    assert args[args.index('--server') + 1] == 'https://auth.diehauswirtschaft.at'
elif path == 'realms/dhw-dev':
    print(json.dumps({'id': 'realm', 'realm': 'dhw-dev'}))
else:
    assert args[args.index('-r') + 1] == 'dhw-dev'
    if verb == 'create':
        # Der erste Schreibversuch reicht für den Test der Bestätigungssperre.
        sys.exit(42)
    assert verb == 'get'
    if path == 'clients':
        print('[{"clientId":"dhw-demo-dev"}]' if os.environ['FAKE_EXISTING'] else '[]')
    elif path == 'client-scopes':
        print(json.dumps([{'name': n, 'protocol': 'openid-connect'} for n in ('roles', 'basic', 'profile')]))
    elif path == 'roles/demo-role':
        print(json.dumps({'id': 'role', 'name': 'demo-role', 'containerId': 'realm',
                          'clientRole': False, 'composite': False}))
    else:
        raise AssertionError(args)
'''


@unittest.skipUnless(shutil.which('bash') and shutil.which('jq'), 'Bash und jq erforderlich')
class KeycloakTestclientTest(unittest.TestCase):
    def test_offline_erlaubt_nur_loopback_und_testclient(self):
        for client, origin in (
            ('dhw-demo', ARGS[1]),
            (ARGS[0], 'https://example.test'),
            (ARGS[0], 'https://127.0.0.1:65536'),
            (ARGS[0], 'http://localhost'),
        ):
            with self.subTest(client=client, origin=origin):
                ergebnis = subprocess.run(['bash', SCRIPT, '--offline', client, origin, ARGS[2]],
                                          capture_output=True, timeout=10)
                self.assertNotEqual(ergebnis.returncode, 0)
        plan = subprocess.check_output(['bash', SCRIPT, '--offline', *ARGS], text=True, timeout=10)
        payload, _ = json.JSONDecoder().raw_decode(plan[plan.index('\n{') + 1:])
        self.assertEqual(payload['redirectUris'], [ARGS[1] + '/auth/callback'])
        self.assertFalse(payload['enabled'])

    @unittest.skipUnless(hasattr(os, 'openpty'), 'Pseudoterminal erforderlich')
    def test_schreibgrenze(self):
        for optionen, antwort, vorhanden, erwartet in (
            ([], '', False, 0),
            (['--apply'], 'nein\n', False, 1),
            (['--apply'], '', True, 1),
            (['--apply'], 'dhw-dev/dhw-demo-dev\n', False, 42),
        ):
            with self.subTest(optionen=optionen, antwort=antwort, vorhanden=vorhanden):
                with tempfile.TemporaryDirectory() as ordner:
                    root = Path(ordner)
                    cli = root / 'kcadm'
                    cli.write_text(f'#!{sys.executable}\n{FAKE}')
                    cli.chmod(0o700)
                    log = root / 'calls'
                    env = dict(os.environ, TMPDIR=ordner, KC_RUNTIME='local', KCADM=str(cli),
                               KC_ADMIN_REALM='master', KC_ADMIN_USER='testadmin', FAKE_LOG=str(log),
                               FAKE_EXISTING='yes' if vorhanden else '')
                    master, slave = os.openpty()
                    try:
                        if antwort:
                            os.write(master, antwort.encode())
                        ergebnis = subprocess.run(['bash', SCRIPT, *optionen, *ARGS], env=env,
                                                  stdin=slave, stdout=slave, stderr=subprocess.PIPE,
                                                  text=True, timeout=10)
                    finally:
                        os.close(slave)
                        os.close(master)
                    self.assertEqual(ergebnis.returncode, erwartet, ergebnis.stderr)
                    zugriffe = log.read_text().splitlines()
                    self.assertEqual(zugriffe[:3], ['config credentials', 'get realms/dhw-dev', 'get clients'])
                    self.assertEqual([z for z in zugriffe[1:] if not z.startswith('get ')],
                                     ['create clients'] if erwartet == 42 else [])
                    self.assertEqual({p.name for p in root.iterdir()}, {'calls', 'kcadm'})
