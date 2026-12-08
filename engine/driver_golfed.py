import os,json,urllib.request as u
Q=lambda p,d='{}':json.load(u.urlopen(os.getenv('MAKEFUN_ENV_URL')+p,d.encode()))
def S(s):
 r=s>>2;return'%c%d'%(98+(s&3)*2-r%2,8-r)
while(k:=(g:=Q('/game'))['status'][0])!='d':
 if k!='y':continue
 t=g['position'];P=[0]*5;G='{"game":%d'%g['game']
 for i in range(32):P['bBwW.'.index(t[i])]|=1<<28-i+i%4*2
 M=E().r(P,(t[33]<'c')*2-1)[0]
 if M:
  f,w,a,b,_,_=M;z=S(f);V=a|b;C=f
  while V|C-w:
   for l,y in J[C]:
    if V>>y&~(sum(P[:4])^1<<f^a^b^V)>>l&1:z+=S(l);C=l;V^=1<<y;break
   else:z+=S(w);break
  Q('/move',G+',"move":"%s"}'%z)
 else:Q('/resign',G+'}')
