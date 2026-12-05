"""Respaldo y restauración de la base de SmartStock AI (versión 0.3.0).

Formato: JSON con meta (versión, fecha, tablas con número de filas y SHA-256 de su contenido) y las filas de cada tabla.
Nunca se respalda la tabla de sesiones. Los usuarios (con contraseñas en hash PBKDF2, nunca en claro) solo se incluyen
en el respaldo por consola; la descarga desde la app los excluye.

Uso por consola (con DATABASE_URL definida trabaja sobre PostgreSQL/Neon; si no, sobre la SQLite local):
  python respaldo.py exportar respaldo.json [--con-usuarios]
  python respaldo.py verificar respaldo.json
  python respaldo.py restaurar respaldo.json DESTINO        DESTINO = carpeta nueva (SQLite) o URL postgresql:// de una base vacía
La restauración exige que el destino esté vacío: nunca sobrescribe datos.
"""
import json,hashlib,sys,os
from pathlib import Path
from core import now

VERSION='0.3.0'
# Orden de restauración. id autonumérico: tablas cuyo contador hay que ajustar en PostgreSQL.
TABLES=[('daily',None),('imports','id'),('forecasts','id'),('warehouses',None),('bin_stock',None),('audits','id'),('audit_lines',None),('movements','id'),('users',None),('auth_events','id')]

def _columns(c,store,table):
    if store.database_url:return [r[0] for r in c.execute("SELECT column_name FROM information_schema.columns WHERE table_name=? ORDER BY ordinal_position",(table,))]
    return [r[1] for r in c.execute(f'PRAGMA table_info({table})')]

def _digest(cols,rows):return hashlib.sha256(json.dumps([cols,rows],ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def export_db(store,include_users=False):
    out={'meta':{'app':'SmartStock AI','version':VERSION,'created':now(),'engine':'postgresql' if store.database_url else 'sqlite','tables':{}},'tables':{}}
    with store.connect() as c:
        for t,_ in TABLES:
            if t=='users' and not include_users:continue
            cols=_columns(c,store,t);order=', '.join(cols[:2])
            rows=[list(r) for r in c.execute(f'SELECT {", ".join(cols)} FROM {t} ORDER BY {order}')]
            out['tables'][t]={'columns':cols,'rows':rows}
            out['meta']['tables'][t]={'rows':len(rows),'sha256':_digest(cols,rows)}
    return out

def verify_backup(b):
    """Comprueba que cada tabla coincide con su huella. Devuelve la lista de tablas alteradas."""
    bad=[t for t,v in b['tables'].items() if b['meta']['tables'].get(t,{}).get('sha256')!=_digest(v['columns'],v['rows']) or b['meta']['tables'][t]['rows']!=len(v['rows'])]
    return {'ok':not bad,'altered_tables':bad,'tables':{t:m['rows'] for t,m in b['meta']['tables'].items()}}

def restore(b,target_store):
    v=verify_backup(b)
    if not v['ok']:raise ValueError(f'El respaldo está alterado: {v["altered_tables"]}')
    with target_store.connect() as c:
        for t,_ in TABLES:
            if t in b['tables'] and c.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]:raise ValueError(f'El destino no está vacío (tabla {t}); no se sobrescriben datos')
        for t,serial in TABLES:
            if t not in b['tables']:continue
            cols=b['tables'][t]['columns'];have=set(_columns(c,target_store,t))
            missing=[x for x in cols if x not in have]
            if missing:raise ValueError(f'La tabla {t} del destino no tiene las columnas {missing}')
            if b['tables'][t]['rows']:
                c.executemany(f'INSERT INTO {t}({", ".join(cols)}) VALUES({", ".join("?"*len(cols))})',[tuple(r) for r in b['tables'][t]['rows']])
            if serial and target_store.database_url:   # que los nuevos id sigan después de los restaurados
                c.execute(f"SELECT setval(pg_get_serial_sequence('{t}','id'),GREATEST((SELECT MAX(id) FROM {t}),1),(SELECT COUNT(*)>0 FROM {t}))")
    return v

def open_store(target):
    """Abre un destino SIN sembrar datos (tablas vacías): URL postgresql:// o carpeta nueva para SQLite."""
    from core import Store
    root=Path(__file__).resolve().parent
    if target.startswith('postgres'):return Store(root,database_url=target,seed=False)
    d=Path(target).resolve()
    if d.exists() and any(d.iterdir()):raise ValueError('La carpeta de destino debe ser nueva o estar vacía')
    old=os.environ.get('SMARTSTOCK_RUNTIME');os.environ['SMARTSTOCK_RUNTIME']=str(d)
    try:return Store(root,database_url='',seed=False)
    finally:
        if old is None:os.environ.pop('SMARTSTOCK_RUNTIME',None)
        else:os.environ['SMARTSTOCK_RUNTIME']=old

if __name__=='__main__':
    a=sys.argv[1:]
    if a[:1]==['exportar'] and len(a)>=2:
        from core import Store
        b=export_db(Store(Path(__file__).resolve().parent),include_users='--con-usuarios' in a)
        Path(a[1]).write_text(json.dumps(b,ensure_ascii=False),encoding='utf-8');print(json.dumps(b['meta'],ensure_ascii=False,indent=1))
    elif a[:1]==['verificar'] and len(a)==2:print(verify_backup(json.loads(Path(a[1]).read_text(encoding='utf-8'))))
    elif a[:1]==['restaurar'] and len(a)==3:print(restore(json.loads(Path(a[1]).read_text(encoding='utf-8')),open_store(a[2])))
    else:print(__doc__)
