import json, os, tempfile, threading, unittest, urllib.request, urllib.error
from unittest.mock import patch
import server as g

class OfficeTests(unittest.TestCase):
    def setUp(self):
        self.key='test-only-strong-dean-access-key-123456'
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.old_rooms=g.ROOMS.copy();g.ROOMS.clear();self.addCleanup(self.restore_rooms)
        for p in (patch.dict(os.environ,{'UNDS_DEAN_KEY':self.key}),patch.object(g,'STATE_FILE',self.tmp.name+'/rooms.json')):
            p.start();self.addCleanup(p.stop)
        self.http=g.ThreadingHTTPServer(('127.0.0.1',0),g.Handler)
        t=threading.Thread(target=self.http.serve_forever,daemon=True);t.start()
        self.addCleanup(self.http.server_close);self.addCleanup(self.http.shutdown)
        self.base='http://127.0.0.1:'+str(self.http.server_port)+'/api/'
    def restore_rooms(self):g.ROOMS.clear();g.ROOMS.update(self.old_rooms)
    def post(self,path,**data):
        req=urllib.request.Request(self.base+path,data=json.dumps(data or {'unused':True}).encode(),headers={'Content-Type':'application/json'})
        try:
            with urllib.request.urlopen(req,timeout=3) as r:return r.status,json.load(r)
        except urllib.error.HTTPError as e:return e.code,json.load(e)
    def test_private_list_and_recover(self):
        room=g.room_create();p=g.join(room,'Test student','','Test')
        for path in ['rooms','recover','delete','create']:
            self.assertNotEqual(self.post('office/'+path,code=room['code'],key='incorrect')[0],200)
        status,j=self.post('office/rooms',key=self.key);self.assertEqual(status,200);self.assertEqual(j['rooms'][0]['students'],1);self.assertNotIn('host',j['rooms'][0]);self.assertNotIn(p['name'],str(j))
        status,j=self.post('office/recover',code=room['code'],key=self.key);self.assertEqual(status,200);self.assertEqual(j['host'],room['host']);self.assertTrue(self.post('state',code=j['code'],host=j['host'])[1]['host'])
    def test_delete_and_persistence(self):
        status,j=self.post('office/create',key=self.key);self.assertEqual(status,200);code=j['code'];g.join(g.ROOMS[code],'Test','','Test');g.persist();g.ROOMS.clear();g.restore();self.assertEqual(self.post('office/recover',key=self.key,code=code)[1]['host'],j['host'])
        self.assertEqual(self.post('office/delete',key=self.key,code=code),(200,{'rooms':[]}));self.assertEqual(self.post('state',code=code,host=j['host'])[1]['kind'],'room_missing');g.ROOMS.clear();g.restore();self.assertNotIn(code,g.ROOMS)
    def test_invalid_and_unconfigured(self):
        room=g.room_create();self.assertEqual(self.post('state',code=room['code'],host='wrong')[1]['kind'],'dean_invalid')
        with patch.dict(os.environ,{'UNDS_DEAN_KEY':''}):self.assertNotEqual(self.post('office/rooms',key='')[0],200)
        self.assertEqual(self.post('state',code=room['code'],host=room['host'])[0],200)

if __name__=='__main__':unittest.main()
