import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

root = Path(os.getenv("DOCUMIND_DATA", Path(__file__).resolve().parents[1] / "data"))
uploads = root / "uploads"
uploads.mkdir(parents=True, exist_ok=True)


@contextmanager
def db():
    c = sqlite3.connect(root / "mind.db", timeout=30)
    c.row_factory = sqlite3.Row
    c.execute("pragma foreign_keys=on")
    try:
        with c:
            yield c
    finally:
        c.close()


def rows(c, q, *args):
    return [dict(r) for r in c.execute(q, args)]


def init():
    with db() as c:
        c.executescript("""
pragma journal_mode=wal;
create table if not exists documents(id integer primary key autoincrement,name text,original text,title text,path text,hash text unique,type text,size integer,pages integer,words integer,characters integer,chunks integer,status text,demo integer,notes text default '',created text default current_timestamp);
create table if not exists pages(doc references documents on delete cascade,num integer,section text,text text,primary key(doc,num));
create table if not exists chunks(id integer primary key autoincrement,doc references documents on delete cascade,num integer,ref text,text text,start integer,end integer,position integer);
create index if not exists bydoc on chunks(doc);
create table if not exists collections(id integer primary key autoincrement,name text unique);
create table if not exists membership(doc references documents on delete cascade,collection references collections on delete cascade,primary key(doc,collection));
create table if not exists conversations(id integer primary key autoincrement,name text,ids text,collection integer,created text default current_timestamp,updated text default current_timestamp);
create table if not exists messages(id integer primary key,chat references conversations on delete cascade,question text,answer text);
create table if not exists citations(message references messages on delete cascade,source text);
create table if not exists summaries(id integer primary key,name text,content text);
create table if not exists comparisons(id integer primary key,name text,content text);
create table if not exists history(id integer primary key,kind text,query text,ids text,latency real,total real,hits integer,created text default current_timestamp);
create table if not exists questions(question text primary key,name text,page integer);
create table if not exists results(id integer primary key,content text);
create table if not exists logs(event text,created text default current_timestamp);
create table if not exists settings(key text primary key,value text);
""")
