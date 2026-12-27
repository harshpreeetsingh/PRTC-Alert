import json, tempfile, threading, unittest
from pathlib import Path
from unittest.mock import patch
from urllib.request import urlopen
from urllib.error import HTTPError
import api, poller

class AlertTests(unittest.TestCase):
    def test_publish_only_after_successful_poll(self):
        from edge import publish
        with tempfile.TemporaryDirectory() as temp, patch.object(poller, 'ROOT', Path(temp)), \
                patch.object(poller, 'QUERIES', ['test']), patch.object(publish, 'publish') as write:
            with patch.object(poller, 'get', side_effect=TimeoutError):
                self.assertFalse(publish.refresh())
            write.assert_not_called()
            with patch.object(poller, 'get', return_value=b'<rss><channel/></rss>'):
                self.assertTrue(publish.refresh())
            write.assert_called_once_with()

    def test_snapshot(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(poller,'ROOT',Path(temp)), patch.object(poller,'QUERIES',['test']):
            xml=b'<rss><channel><item><title>PRTC update</title><link>https://example.com/news</link><pubDate>Tue, 22 Dec 2026 10:00:00 GMT</pubDate></item></channel></rss>'
            with patch.object(poller,'get',return_value=xml):
                poller.poll()
            f=Path(temp)/'incidents.json'
            saved=f.read_bytes()
            self.assertEqual(len(json.loads(saved)['incidents']),1)
            with patch.object(poller,'get',side_effect=TimeoutError):
                poller.poll()
            self.assertEqual(saved,f.read_bytes())

    def test_public_files(self):
        with api.ThreadingHTTPServer(('127.0.0.1',0),api.Handler) as server:
            threading.Thread(target=server.serve_forever,daemon=True).start()
            base='http://127.0.0.1:'+str(server.server_port)
            try:
                with urlopen(base+'/app.js') as response:
                    self.assertEqual(response.headers.get_content_type(),'text/javascript')
                    self.assertEqual(response.headers['X-Content-Type-Options'],'nosniff')
                with self.assertRaises(HTTPError) as err:
                    urlopen(base+'/api.py')
                self.assertEqual(err.exception.code,404)
            finally:server.shutdown()

if __name__=='__main__':unittest.main()
