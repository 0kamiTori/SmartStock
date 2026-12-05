"""Autenticación y roles (versión 0.3.0).

- Contraseñas: PBKDF2-HMAC-SHA256 con sal aleatoria y 240.000 iteraciones (biblioteca estándar). Nunca se guardan en claro.
- Sesiones: token aleatorio de 256 bits en una cookie HttpOnly; en la base solo se guarda su SHA-256. Caducan a las 8 horas.
  Al vivir en la base, la sesión vale igual en Render y en Vercel y entre instancias.
- Bloqueo: 5 intentos fallidos seguidos bloquean la cuenta 5 minutos.
- Roles jerárquicos: consulta (1) < auditor (2) < aprobador (3).
- Registro de accesos (auth_events): inicios de sesión, fallos, cierres y cambios de contraseña.

Gestión de usuarios por consola:
  python auth.py crear USUARIO "Nombre visible" ROL      (pide la contraseña sin mostrarla)
  python auth.py listar | desactivar USUARIO | clave USUARIO
Con DATABASE_URL definida actúa sobre PostgreSQL (Neon); si no, sobre la base SQLite local.
"""
import hashlib,hmac,secrets,json,os
from datetime import datetime,timedelta,timezone
from core import now

ROLES={'consulta':1,'auditor':2,'aprobador':3}
ROLE_NAMES={'consulta':'Consulta','auditor':'Auditor','aprobador':'Aprobador'}
ITERATIONS=240_000;SESSION_HOURS=8;MAX_FAILED=5;LOCK_MINUTES=5;MIN_PASSWORD=10
SCHEMA=('CREATE TABLE IF NOT EXISTS users(username TEXT PRIMARY KEY,name TEXT,role TEXT,salt TEXT,pwhash TEXT,active INTEGER,failed INTEGER,locked_until TEXT,created TEXT);'
        'CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY,username TEXT,created TEXT,expires TEXT);'
        'CREATE TABLE IF NOT EXISTS auth_events(id INTEGER PRIMARY KEY,created TEXT,username TEXT,event TEXT);')
# Solo para uso local (SMARTSTOCK_DEMO_USERS=1). NUNCA activar en un despliegue público.
DEMO_USERS=[('consulta','Usuario de consulta','consulta','consulta-demo-2026'),('auditor','Laura Gómez (auditora)','auditor','auditor-demo-2026'),('aprobador','Carlos Ruiz (jefe de inventario)','aprobador','aprobador-demo-2026')]

class AuthError(Exception):
    """401: no hay sesión válida o las credenciales no son correctas."""
class Forbidden(Exception):
    """403: la sesión es válida pero el rol no alcanza."""

def _utc():return datetime.now(timezone.utc)
def hash_password(password,salt=None):
    salt=salt or secrets.token_hex(16)
    return salt,hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),ITERATIONS).hex()
def _token_hash(token):return hashlib.sha256(token.encode()).hexdigest()

class Auth:
    def __init__(self,store,seed=True):
        self.s=store
        with store.connect() as c:
            c.executescript(SCHEMA)
            if seed and os.environ.get('SMARTSTOCK_DEMO_USERS')=='1' and not c.execute('SELECT COUNT(*) FROM users').fetchone()[0]:
                for u,n,r,p in DEMO_USERS:self._insert(c,u,n,r,p)

    def _insert(self,c,username,name,role,password):
        salt,h=hash_password(password)
        c.execute('INSERT INTO users VALUES(?,?,?,?,?,?,?,?,?)',(username,name,role,salt,h,1,0,None,now()))

    @staticmethod
    def _validate(username,name,role,password):
        if not isinstance(username,str) or not 3<=len(username)<=30 or not all(ch.isalnum() or ch in '._-' for ch in username):raise ValueError('Usuario: 3 a 30 letras, números, punto, guion o guion bajo')
        if not isinstance(name,str) or not 1<=len(name.strip())<=80:raise ValueError('Nombre: 1 a 80 caracteres')
        if role not in ROLES:raise ValueError('Rol no válido: consulta, auditor o aprobador')
        Auth._check_password(password)
    @staticmethod
    def _check_password(password):
        if not isinstance(password,str) or not MIN_PASSWORD<=len(password)<=128:raise ValueError(f'La contraseña debe tener entre {MIN_PASSWORD} y 128 caracteres')

    def create_user(self,username,name,role,password):
        self._validate(username,name,role,password)
        with self.s.connect() as c:
            if c.execute('SELECT 1 FROM users WHERE username=?',(username,)).fetchone():raise ValueError('Ese usuario ya existe')
            self._insert(c,username,name.strip(),role,password);self._event(c,username,'usuario_creado')
        return {'username':username,'name':name.strip(),'role':role}

    def _event(self,c,username,event):c.execute('INSERT INTO auth_events(created,username,event) VALUES(?,?,?)',(now(),username,event))

    def login(self,username,password):
        if not isinstance(username,str) or not isinstance(password,str) or len(username)>30 or len(password)>128:raise AuthError('Usuario o contraseña incorrectos')
        error=None   # el error se lanza DESPUÉS de confirmar la transacción, para que el fallo y el bloqueo queden guardados
        with self.s.connect() as c:
            r=c.execute('SELECT name,role,salt,pwhash,active,failed,locked_until FROM users WHERE username=?',(username,)).fetchone()
            if not r:
                hash_password(password)   # mismo tiempo de respuesta exista o no el usuario
                self._event(c,username[:30],'login_fallido');error='Usuario o contraseña incorrectos'
            else:
                name,role,salt,h,active,failed,locked=r
                if locked and datetime.fromisoformat(locked)>_utc():
                    self._event(c,username,'login_bloqueado');error='Cuenta bloqueada temporalmente por intentos fallidos. Intenta de nuevo en unos minutos.'
                elif not active or not hmac.compare_digest(hash_password(password,salt)[1],h):
                    failed=(failed or 0)+1;lock=(_utc()+timedelta(minutes=LOCK_MINUTES)).isoformat() if failed>=MAX_FAILED else None
                    c.execute('UPDATE users SET failed=?,locked_until=? WHERE username=?',(0 if lock else failed,lock,username))
                    self._event(c,username,'login_fallido'+('_bloqueo' if lock else ''));error='Usuario o contraseña incorrectos'
                else:
                    token=secrets.token_urlsafe(32);t=_utc()
                    c.execute('UPDATE users SET failed=0,locked_until=NULL WHERE username=?',(username,))
                    c.execute('DELETE FROM sessions WHERE expires<?',(t.isoformat(),))
                    c.execute('INSERT INTO sessions VALUES(?,?,?,?)',(_token_hash(token),username,t.isoformat(),(t+timedelta(hours=SESSION_HOURS)).isoformat()))
                    self._event(c,username,'login')
        if error:raise AuthError(error)
        return token,{'username':username,'name':name,'role':role,'role_name':ROLE_NAMES[role],'level':ROLES[role]}

    def user_for(self,token):
        if not token or len(token)>100:return None
        with self.s.connect() as c:
            r=c.execute('SELECT u.username,u.name,u.role,u.active,s.expires FROM sessions s JOIN users u ON u.username=s.username WHERE s.token_hash=?',(_token_hash(token),)).fetchone()
        if not r or not r[3] or datetime.fromisoformat(r[4])<=_utc():return None
        return {'username':r[0],'name':r[1],'role':r[2],'role_name':ROLE_NAMES[r[2]],'level':ROLES[r[2]]}

    def require(self,token,min_role='consulta'):
        u=self.user_for(token)
        if not u:raise AuthError('Inicia sesión para continuar')
        if u['level']<ROLES[min_role]:raise Forbidden(f'Tu rol ({u["role_name"]}) no permite esta acción; se requiere {ROLE_NAMES[min_role]}.')
        return u

    def logout(self,token):
        if not token:return
        with self.s.connect() as c:
            r=c.execute('SELECT username FROM sessions WHERE token_hash=?',(_token_hash(token),)).fetchone()
            c.execute('DELETE FROM sessions WHERE token_hash=?',(_token_hash(token),))
            if r:self._event(c,r[0],'logout')

    def change_password(self,username,current,new):
        self._check_password(new)
        with self.s.connect() as c:
            salt,h=c.execute('SELECT salt,pwhash FROM users WHERE username=?',(username,)).fetchone()
            if not isinstance(current,str) or not hmac.compare_digest(hash_password(current,salt)[1],h):raise ValueError('La contraseña actual no es correcta')
            s2,h2=hash_password(new);c.execute('UPDATE users SET salt=?,pwhash=? WHERE username=?',(s2,h2,username))
            c.execute('DELETE FROM sessions WHERE username=?',(username,))   # cierra todas sus sesiones
            self._event(c,username,'cambio_clave')

    def set_password(self,username,new):
        self._check_password(new)
        with self.s.connect() as c:
            s2,h2=hash_password(new)
            if c.execute('UPDATE users SET salt=?,pwhash=?,failed=0,locked_until=NULL WHERE username=?',(s2,h2,username)).rowcount!=1:raise ValueError('Usuario no encontrado')
            c.execute('DELETE FROM sessions WHERE username=?',(username,));self._event(c,username,'clave_restablecida')

    def deactivate(self,username):
        with self.s.connect() as c:
            if c.execute('UPDATE users SET active=0 WHERE username=?',(username,)).rowcount!=1:raise ValueError('Usuario no encontrado')
            c.execute('DELETE FROM sessions WHERE username=?',(username,));self._event(c,username,'desactivado')

    def users(self):
        with self.s.connect() as c:
            return [{'username':u,'name':n,'role':r,'active':bool(a),'created':cr} for u,n,r,a,cr in c.execute('SELECT username,name,role,active,created FROM users ORDER BY username')]

    def events(self,limit=100):
        with self.s.connect() as c:
            return [{'id':i,'created':d,'username':u,'event':e} for i,d,u,e in c.execute('SELECT id,created,username,event FROM auth_events ORDER BY id DESC LIMIT ?',(limit,))]

if __name__=='__main__':
    import sys,getpass
    from pathlib import Path
    from core import Store
    s=Store(Path(__file__).resolve().parent);a=s.auth;args=sys.argv[1:]
    def ask():
        p=getpass.getpass('Contraseña: ');
        if p!=getpass.getpass('Repite la contraseña: '):sys.exit('Las contraseñas no coinciden')
        return p
    if args[:1]==['crear'] and len(args)==4:print(a.create_user(args[1],args[2],args[3],ask()))
    elif args[:1]==['listar']:[print(u) for u in a.users()]
    elif args[:1]==['desactivar'] and len(args)==2:a.deactivate(args[1]);print('desactivado')
    elif args[:1]==['clave'] and len(args)==2:a.set_password(args[1],ask());print('contraseña cambiada')
    else:print(__doc__)
