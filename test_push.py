import base64, json, os, subprocess, sys, tempfile, unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from unittest.mock import patch, MagicMock
from contextlib import closing
import alerts, push, poller

class Notifications(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        env = patch.dict(os.environ, PUSH_DIR=temp.name, PUSH_ORIGIN='https://example.org', NTFY_TOPIC='x'*42)
        env.start()
        self.addCleanup(env.stop)
        subprocess.run([sys.executable,'push.py'],check=True)
        self.info = dict(endpoint='https://fcm.googleapis.com/fcm/send/example-only',
                         keys={'auth':base64.urlsafe_b64encode(os.urandom(16)).decode().rstrip('='),'p256dh':push.public_key()})
        self.item = dict(id='1',title='PRTC strike in Punjab',published=datetime.now(timezone.utc).isoformat(),
                         sources=[dict(name='Test')],original_url='https://news.google.com/example')

    def test_encrypted_delivery(self):
        push.update(self.info)
        push.update(self.info)
        self.item['published']=datetime.now(timezone.utc).isoformat()
        with patch('requests.Session.request',return_value=MagicMock(status_code=201)) as send:
            push.send([self.item])
            push.send([self.item])
            self.assertEqual(send.call_count,1)
            self.assertFalse(send.call_args.kwargs['allow_redirects'])
            self.assertNotIn(b'PRTC',send.call_args.kwargs['data'])
        self.item['id']='2'
        with patch('requests.Session.request',return_value=MagicMock(status_code=410)):
            push.send([self.item])
        with closing(push.db()) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM devices').fetchone()[0],0)

    def test_unsubscribe(self):
        push.update(self.info)
        push.update(self.info,True)
        with closing(push.db()) as db:
            self.assertFalse(db.execute('SELECT * FROM devices').fetchall())
        with self.assertRaises(ValueError):
            push.update(dict(self.info,endpoint='https://example.com/not-a-push-endpoint'))

    def test_native(self):
        state=self.root/'seen'
        news=self.root/'incidents.json'
        with patch.object(poller,'ROOT',self.root), patch.object(poller,'poll'), patch.object(alerts,'urlopen') as send:
            send.return_value.__enter__.return_value.status=200
            news.write_text(json.dumps(dict(incidents=[self.item])))
            alerts.native(state)
            alerts.native(state)
            send.assert_not_called()
            self.item['id']='2'
            news.write_text(json.dumps(dict(incidents=[self.item])))
            alerts.native(state)
            alerts.native(state)
            send.assert_called_once()
        stale=(datetime.now(timezone.utc)-timedelta(days=1)).isoformat()
        self.assertEqual(list(alerts.recent([dict(self.item,published=stale),dict(self.item,title='PRTC sports')])),[])

if __name__=='__main__': unittest.main()
