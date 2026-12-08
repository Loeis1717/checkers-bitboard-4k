# UNVERIFIED PROTOCOL — SIZE ESTIMATE ONLY (Stream D, 7 Dec 2026).
# This is a MINIMAL env-driver sketch for Tiny Checkers, written ONLY to
# measure how many bytes a driver costs inside the 4,096-byte main.py.
# It is NOT a working driver and NOT part of any submission:
#  - the kit (program/env/server.mjs + sdk/makefun_agent.py) was never
#    downloaded, so endpoint paths, HTTP verbs and JSON field names are
#    UNVERIFIED. The sketch assumes POST /game, /move, /resign with JSON
#    (the shape stated in MISSION_02_TINY_CHECKERS_FEASIBILITY.md section 2)
#    and a 64-element board list in the /game reply (pure guess).
#  - verified facts it DOES use: env at MAKEFUN_ENV_URL; moves as
#    run-together algebraic squares (c3d4, a3c5e7); stdlib only;
#    deterministic fixed-node search; 10 s/move, 360 s/trial.
# The engine symbols it references (E, J, s) are those of checkers_golf.py.
# Size of this sketch (driver only, no engine) is the estimate to add to
# the 3,784-byte engine when checking the 4,096-byte cap.
import os,json,urllib.request as u
U=os.environ['MAKEFUN_ENV_URL']
def Q(p,d=None):
 r=u.urlopen(U+p,data=json.dumps(d).encode()if d else None);return json.loads(r.read())
def S(s):
 r=s>>2;return chr(97+(s&3)*2+(r%2==0))+str(8-r)
def A(m,P):
 f,t,cm,ck,r,w=m;z=[f];c=cur=f;v=cm|ck;O=P[0]|P[1]|P[2]|P[3]
 while v:
  for l,y in J[cur]:
   if v>>y&1 and not O>>l&1:z.append(l);cur=l;v^=1<<y;break
 return ''.join(map(S,z))
def B(b):
 P=[0,0,0,0]
 for i,x in enumerate(b):
  if x:
   r,c=i//8,i%8;s=4*r+(c-(r%2==0))//2
   P[0 if x==1 else 1 if x==2 else 2 if x==-1 else 3]|=1<<s
 return tuple(P)
N=E()
while 1:
 g=Q('/game')
 if g.get('over'):break
 P=B(g['board']);e=1 if g['side']=='red' else -1
 m,_,_,_=N.r(P,e)
 if not m:Q('/resign',{});break
 Q('/move',{'move':A(m,P)})
