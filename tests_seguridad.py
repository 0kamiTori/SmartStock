"""Pruebas de autenticación, roles y respaldo (0.3.0). Ejecutar: python tests_seguridad.py"""
import unittest,tempfile,shutil,json,threading,http.client,os
from datetime import datetime,timedelta,timezone
from pathlib import Path
from core import Store
from app import make_handler,ThreadingHTTPServer
from auth import AuthError,Forbidden,MAX_FAILED
import respaldo

class Seguridad(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        for d in ['data','models']:shutil.copytree(Path(__file__).parent/d,self.root/d)
        self.s=Store(self.root);a=self.s.auth
        a.create_user('consulta1','Consulta','consulta','clave-consulta-1');a.create_user('auditor1','Auditora','auditor','clave-auditor-1')
        a.create_user('jefe1','Jefe Uno','aprobador','clave-jefe-0001');a.create_user('jefe2','Jefe Dos','aprobador','clave-jefe-0002')
    def tearDown(self):self.tmp.cleanup()

    def test_password_never_stored_in_clear(self):
        with self.s.connect() as c:rows=c.execute('SELECT salt,pwhash FROM users').fetchall()
        self.assertTrue(all(len(h)==64 and 'clave' not in h for _,h in rows));self.assertEqual(len({s for s,_ in rows}),4)   # sal distinta por usuario

    def test_login_and_wrong_password(self):
        tok,u=self.s.auth.login('auditor1','clave-auditor-1');self.assertEqual(u['role'],'auditor');self.assertEqual(self.s.auth.user_for(tok)['username'],'auditor1')
        with self.s.connect() as c:self.assertNotIn(tok,[r[0] for r in c.execute('SELECT token_hash FROM sessions')])   # solo se guarda el hash del token
        for bad in [('auditor1','mala-clave-123'),('nadie','clave-auditor-1'),('auditor1',None)]:
            with self.assertRaises(AuthError):self.s.auth.login(*bad)

    def test_lockout_after_failed_attempts(self):
        for _ in range(MAX_FAILED):
            with self.assertRaises(AuthError):self.s.auth.login('consulta1','clave-incorrecta')
        with self.assertRaisesRegex(AuthError,'bloqueada'):self.s.auth.login('consulta1','clave-consulta-1')   # ni con la clave buena
        with self.s.connect() as c:c.execute('UPDATE users SET locked_until=? WHERE username=?',((datetime.now(timezone.utc)-timedelta(seconds=1)).isoformat(),'consulta1'))
        self.assertTrue(self.s.auth.login('consulta1','clave-consulta-1')[0])

    def test_session_expiry_and_logout(self):
        tok,_=self.s.auth.login('jefe1','clave-jefe-0001')
        with self.s.connect() as c:c.execute('UPDATE sessions SET expires=?',((datetime.now(timezone.utc)-timedelta(seconds=1)).isoformat(),))
        self.assertIsNone(self.s.auth.user_for(tok))
        tok,_=self.s.auth.login('jefe1','clave-jefe-0001');self.s.auth.logout(tok);self.assertIsNone(self.s.auth.user_for(tok))

    def test_roles(self):
        tok,_=self.s.auth.login('consulta1','clave-consulta-1')
        self.assertEqual(self.s.auth.require(tok)['role'],'consulta')
        with self.assertRaises(Forbidden):self.s.auth.require(tok,'auditor')
        with self.assertRaises(AuthError):self.s.auth.require(None)

    def test_password_change_closes_sessions(self):
        tok,_=self.s.auth.login('auditor1','clave-auditor-1')
        with self.assertRaises(ValueError):self.s.auth.change_password('auditor1','mala','nueva-clave-segura')
        with self.assertRaises(ValueError):self.s.auth.change_password('auditor1','clave-auditor-1','corta')
        self.s.auth.change_password('auditor1','clave-auditor-1','nueva-clave-segura');self.assertIsNone(self.s.auth.user_for(tok))
        self.assertTrue(self.s.auth.login('auditor1','nueva-clave-segura')[0])

    def test_separation_of_duties(self):
        j1=self.s.auth.require(self.s.auth.login('jefe1','clave-jefe-0001')[0]);j2=self.s.auth.require(self.s.auth.login('jefe2','clave-jefe-0002')[0])
        a=self.s.wh.create({'warehouse_id':'ALM-GIR'},j1);self.s.wh.simulate(a['id'])
        with self.assertRaisesRegex(ValueError,'Separación de funciones'):self.s.wh.close(a['id'],True,user=j1)
        c=self.s.wh.close(a['id'],True,user=j2);self.assertEqual(c['auditor'],'Jefe Uno (jefe1)');self.assertEqual(c['approved_by'],'Jefe Dos (jefe2)')
        self.assertTrue(self.s.wh.verify()['ok'])

    def test_events_logged(self):
        with self.assertRaises(AuthError):self.s.auth.login('jefe1','mala-clave-000')
        self.s.auth.login('jefe1','clave-jefe-0001');ev=[e['event'] for e in self.s.auth.events()]
        self.assertIn('login',ev);self.assertIn('login_fallido',ev)

    def test_backup_restore_roundtrip(self):
        j1=self.s.auth.require(self.s.auth.login('auditor1','clave-auditor-1')[0]);j2=self.s.auth.require(self.s.auth.login('jefe1','clave-jefe-0001')[0])
        a=self.s.wh.create({'warehouse_id':'ALM-FLO'},j1);self.s.wh.simulate(a['id']);self.s.wh.close(a['id'],True,user=j2);self.s.forecast('SKU-1003')
        b=respaldo.export_db(self.s,include_users=True);self.assertNotIn('sessions',b['tables']);self.assertTrue(respaldo.verify_backup(b)['ok'])
        dest=self.root/'restaurada';t=respaldo.open_store(str(dest));respaldo.restore(json.loads(json.dumps(b)),t)
        b2=respaldo.export_db(t,include_users=True)
        self.assertEqual({k:v['sha256'] for k,v in b['meta']['tables'].items()},{k:v['sha256'] for k,v in b2['meta']['tables'].items()})
        self.assertTrue(t.wh.verify()['ok']);self.assertEqual(t.products(),self.s.products());self.assertTrue(t.auth.login('jefe1','clave-jefe-0001')[0])
        with self.assertRaisesRegex(ValueError,'no está vacío'):respaldo.restore(b,t)
        b['tables']['movements']['rows'][0][5]+=1
        with self.assertRaisesRegex(ValueError,'alterado'):respaldo.restore(b,respaldo.open_store(str(self.root/'otra')))
        self.assertNotIn('users',respaldo.export_db(self.s)['tables'])   # la descarga desde la app no incluye usuarios

    def test_http_auth_and_roles(self):
        srv=ThreadingHTTPServer(('127.0.0.1',0),make_handler(self.s));th=threading.Thread(target=srv.serve_forever,daemon=True);th.start()
        try:
            def call(method,path,body=None,cookie=None,extra=None):
                c=http.client.HTTPConnection('127.0.0.1',srv.server_port);h={'Content-Type':'application/json',**(extra or {})}
                if cookie:h['Cookie']=cookie
                c.request(method,path,body=None if body is None else json.dumps(body),headers=h);r=c.getresponse();data=r.read();c.close()
                return r.status,r.getheader('Set-Cookie'),data
            self.assertEqual(call('GET','/')[0],200)
            for path in ['/api/products','/api/warehouses','/api/audits','/api/session']:self.assertEqual(call('GET',path)[0],401,path)
            self.assertEqual(call('POST','/api/forecast',{'sku':'SKU-1001'})[0],401)
            self.assertEqual(call('POST','/api/login',{'username':'consulta1','password':'mala-clave-1'})[0],401)
            st,ck,_=call('POST','/api/login',{'username':'consulta1','password':'clave-consulta-1'});self.assertEqual(st,200)
            self.assertIn('HttpOnly',ck);self.assertIn('SameSite=Strict',ck);self.assertNotIn('Secure',ck)
            consulta=ck.split(';')[0]
            self.assertEqual(call('GET','/api/products',cookie=consulta)[0],200)
            self.assertEqual(call('POST','/api/forecast',{'sku':'SKU-1001'},consulta)[0],200)
            self.assertEqual(call('POST','/api/audits',{'warehouse_id':'ALM-GIR'},consulta)[0],403)
            self.assertEqual(call('GET','/api/backup',cookie=consulta)[0],403)
            _,ck2,_=call('POST','/api/login',{'username':'jefe1','password':'clave-jefe-0001'},extra={'X-Forwarded-Proto':'https'})
            self.assertIn('Secure',ck2);jefe=ck2.split(';')[0]
            st,_,data=call('GET','/api/backup',cookie=jefe);self.assertEqual(st,200);self.assertTrue(respaldo.verify_backup(json.loads(data))['ok'])
            self.assertEqual(call('GET','/api/auth/events',cookie=jefe)[0],200)
            self.assertEqual(call('POST','/api/logout',{},jefe)[0],200);self.assertEqual(call('GET','/api/products',cookie=jefe)[0],401)
        finally:srv.shutdown();srv.server_close();th.join()

if __name__=='__main__':unittest.main(verbosity=2)
