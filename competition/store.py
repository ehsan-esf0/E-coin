"""Local instructor-owned registry and benchmark evidence database."""
import sqlite3
import math
import uuid
from common.crypto import is_valid_address

class Store:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.execute('PRAGMA foreign_keys=ON')
        self.db.executescript('''CREATE TABLE IF NOT EXISTS students(id TEXT PRIMARY KEY,name TEXT NOT NULL,address TEXT UNIQUE NOT NULL);
        CREATE TABLE IF NOT EXISTS results(id TEXT PRIMARY KEY,student TEXT NOT NULL REFERENCES students(id), profile TEXT NOT NULL, attempts INTEGER NOT NULL, elapsed_ns INTEGER NOT NULL, area INTEGER NOT NULL, evidence TEXT NOT NULL, job TEXT UNIQUE NOT NULL, mode TEXT NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP);''')
    def register(self,name,address):
        if not name.strip() or len(name)>100 or not is_valid_address(address): raise ValueError('Invalid student')
        sid=uuid.uuid4().hex
        with self.db: self.db.execute('INSERT INTO students VALUES(?,?,?)',(sid,name.strip(),address))
        return sid
    def record(self,student,profile,job,elapsed_ns,area,evidence,mode):
        if mode not in ('demo','supervised','simulation') or not profile.strip() or not evidence.strip() or type(area) is not int or area<=0 or type(elapsed_ns) is not int or elapsed_ns<=0: raise ValueError('Invalid evidence')
        job.payload()
        with self.db: self.db.execute('INSERT INTO results(id,student,profile,attempts,elapsed_ns,area,evidence,job,mode) VALUES(?,?,?,?,?,?,?,?,?)',(uuid.uuid4().hex,student,profile,job.last-job.first+1,elapsed_ns,area,evidence,job.payload().hex(),mode))
    def rankings(self,profile,mode='supervised'):
        rows=self.db.execute('SELECT s.id,s.name,r.attempts,r.elapsed_ns,r.area,r.id FROM results r JOIN students s ON s.id=r.student WHERE profile=? AND mode=?',(profile,mode)).fetchall()
        from fractions import Fraction
        best={}
        for sid,name,n,t,a,rid in rows:
            score=Fraction(256*n*10**9,t*a)
            if sid not in best or score>best[sid][0]: best[sid]=(score,name,rid)
        return [dict(student=sid,name=name,score=float(score),result=rid) for sid,(score,name,rid) in sorted(best.items(),key=lambda x:(-x[1][0],x[0]))]
    def close(self): self.db.close()
