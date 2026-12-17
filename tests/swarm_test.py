"""No provider traffic. Exercise the HTTP boundary and a stand-in for t3-local."""
import http.client
import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch, Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
with patch.dict(sys.modules, experiment=Mock()):
    import dashboard
swarm = dashboard.swarm


class SwarmTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.cat = dict(supervised=True, projects=[dict(id='project',supervised=True)], agents=[
            dict(id=k, models=[dict(id=k+'-model', efforts=[dict(id='medium')],
                                     option='effort' if k=='claudeAgent' else 'reasoningEffort')])
            for k in swarm.ROLES])
        self.body = dict(requestId='a'*32, task='check $(echo x)', config=dict(
            project='project', mode='staged', roles={
                k:dict(model=k+'-model', effort='medium', duty=k+' duty') for k in swarm.ROLES}))
        self.cli = root/'test-cli'
        self.cli.write_text("""#!/usr/bin/env python3
import json,sys,pathlib
with pathlib.Path(__file__).with_name('calls').open('a') as f:
    print(json.dumps([sys.argv,sys.stdin.read()]),file=f)
print(json.dumps({'projectId':sys.argv[-2],'threadId':'test'}))
""")
        self.cli.chmod(0o700)
        override = patch.multiple(swarm, STORE=root, CLI=self.cli, catalog=lambda:self.cat)
        override.start()
        self.addCleanup(override.stop)

    def test_handoff(self):
        self.assertTrue(swarm.submit(self.body,False)['saved'])
        self.assertEqual(swarm.read(swarm.STORE/'config.json'),self.body['config'])
        for _ in range(2):
            self.assertEqual(swarm.submit(self.body,True)['id'],'test')
        args,message=json.loads((swarm.STORE/'calls').read_text())
        self.assertEqual(args[-2:],['project','-'])
        for v in ['codex-model','reasoningEffort=medium']:
            self.assertIn(v,args)
        for text in ['"effort": "medium"','"reasoningEffort": "medium"','确认 V2',
                     'approval-required','claudeAgent-model','rw_deepseek-model',self.body['task']]:
            self.assertIn(text,message)
        self.assertEqual((swarm.STORE/'config.json').stat().st_mode & 0o777,0o600)

    def test_parallel(self):
        self.body['config']['mode']='parallel'
        with self.assertRaises(swarm.Invalid):
            swarm.submit(self.body,True)
        self.body['steps']='1+2'
        swarm.submit(self.body,True)
        self.assertIn('1+2',(swarm.STORE/'calls').read_text())

    def test_invalid(self):
        for field,key in [(self.body['config'],'project'),(self.body['config']['roles']['codex'],'model'),
                          (self.body['config']['roles']['rw_deepseek'],'effort'),(self.cat,'supervised'),
                          (self.cat['projects'][0],'supervised')]:
            with patch.dict(field,{key:False}),self.assertRaises(swarm.Invalid):
                swarm.submit(self.body,True)
        self.assertFalse((swarm.STORE/'calls').exists())

    def test_http(self):
        with dashboard.ThreadingHTTPServer(('127.0.0.1',0),dashboard.Handler) as server:
            threading.Thread(target=server.serve_forever,daemon=True).start()
            try:
                h={'Host':'127.0.0.1:8770','Origin':'http://127.0.0.1:8770',
                   'Content-Type':'application/json','X-RW-CSRF':swarm.CSRF}
                for extra,code in [({'Origin':'https://example.org'},403),({'Host':'example.org'},403),
                                   ({'X-RW-CSRF':'wrong'},403),({'Sec-Fetch-Site':'cross-site'},403),({},200)]:
                    c=http.client.HTTPConnection(*server.server_address,timeout=3)
                    c.request('POST','/api/swarm/start',json.dumps(self.body),h|extra)
                    r=c.getresponse()
                    self.assertEqual(r.status,code)
                    r.read()
                    c.close()
            finally:
                server.shutdown()


if __name__=='__main__':
    unittest.main()
