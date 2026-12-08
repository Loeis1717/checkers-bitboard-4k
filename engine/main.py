def F(r,c):return 4*r+(c+r%2-1)//2 if r>>3==0==c>>3 else-1
W=[[[]for _ in' '*32]for _ in' '*3];J=[[]for _ in' '*32]
for s in range(32):
 r=s>>2;q=(s&3)*2+1-r%2
 for a in-1,1:
  for b in-1,1:
   t=F(r+a,q+b)
   if t>=0:W[2][s]+=t,;W[a>0][s]+=t,
   l=F(r+2*a,q+2*b)
   if l>=0:J[s]+=(l,t),
A=[128-4*(s>>2)+6*(s>27)for s in range(32)]
U=[306-abs(5-4*(s&3)+2*(s>>2&1))-abs(7-2*(s>>2))for s in range(32)]
I=-10**9
def v(P):
 s=0
 for B,T,g in zip(P,(A,U,A,U),(1,1,-1,-1)):
  while B:
   l=B&-B;B^=l;s+=g*T[(1-g)//2*31+g*(l.bit_length()-1)]
 return s
def d(u,f,P,e,m,n,w,o):
 v=sum(P[:4]);p,q=P[2:4]if e>0 else P[:2];x=0
 for l,y in J[u]:
  if v>>l&1:continue
  z=1<<y;g=p&z;h=q&z
  if not g|h:continue
  Q=[*P];i=2*(e<0)+w;Q[i]^=1<<u|1<<l;j=2*(e>0);Q[j]&=~z;Q[j+1]&=~z;Q=tuple(Q)
  if 0<=l-(e<0)*28<4 and not w:o+=(f,l,m|g,n|h,1,w),
  else:d(l,f,Q,e,m|g,n|h,w,o)
  x=1
 if x<1 and m|n:o+=(f,u,m,n,0,w),
def c(P,e):
 o=[];b=2*(e<0);q=P[b]|P[b+1];k=P[b+1]
 while q:
  l=q&-q;q^=l;z=l.bit_length()-1;d(z,z,P,e,0,0,k&l>0,o)
 return o
def h(P,e):
 o=[];v=sum(P[:4]);b=2*(e<0)
 for q,Wx,kg in((P[b],e<0,0),(P[b+1],2,1)):
  while q:
   l=q&-q;q^=l;z=l.bit_length()-1
   for t in W[Wx][z]:
    if not v>>t&1:o+=(z,t,0,0,(t>27 if e<0 else t<4)*(1-kg),kg),
 return o
def m(P,e):return c(P,e)or h(P,e)
def p(P,e,v):
 f,t,m,n,r,w=v;Q=[*P];i=2*(e<0)
 if r:Q[i]^=1<<f;Q[i+1]|=1<<t
 else:Q[i+w]^=1<<f|1<<t
 Q[2-i]&=~m;Q[3-i]&=~n
 return tuple(Q)
def o(v,t,K,Y,e):
 f,s,m,n,r,w=v
 if t and(f,s)==t[:2]:return-10**7
 if m|n:return-(m.bit_count()+n.bit_count()*3)*1000
 if K and(f,s)in K:return-10**5
 return-Y[e<0][f][s]
class E:
 def __init__(self,n=25000):self.n=n
 def r(self,P,e):
  self.c=0;self.T={};self.K=[[None]*2 for _ in' '*256];self.Y=[[[0]*32 for _ in' '*32]for _ in'  ']
  L=m(P,e)
  if not L:return None,-10**5,0,0
  b,y=L[0],I;g=0
  for z in range(2,17,2):
   if self.c>=self.n:break
   a=I;B,S=None,I;O=sorted(L,key=lambda x:o(x,None,None,self.Y,e));u=1
   for x in O:
    w=-self.f(p(P,e,x),-e,z-1,I,-a,1)
    if self.c>=self.n:u=0;break
    if w>S:S,B=w,x
    if w>a:a=w
   if not u:break
   if B!=None:b,y=B,S;g=z
   if abs(y)>=99000:break
  return b,y,g,self.c
 def f(self,P,e,z,a,b,y):
  self.c+=1;Y=self.Y
  if self.c>=self.n:return v(P)*e
  k=P+(e,);t=None;H=self.T.get(k)
  if H:
   F,V,D,M=H
   if D>=z and(F<1 or F==1 and V>=b or F>1 and V<=a):return V
   t=M
  if z<=0:return self.q(P,e,a,b)
  L=m(P,e)
  if not L:return-10**5+y
  g=a;K=self.K[y]if y<256 else[None]*2
  L.sort(key=lambda x:o(x,t,K,Y,e))
  s=I;B=None
  for x in L:
   w=-self.f(p(P,e,x),-e,z-1,-b,-a,y+1)
   if w>s:s,B=w,x
   if s>a:a=s
   if a>=b or self.c>=self.n:break
  if self.c>=self.n:return s
  F=2 if s<=g else 1 if s>=b else 0
  self.T[k]=(F,s,z,B)
  if F==1 and B and y<256:
   i,j=B[0],B[1]
   if not(B[2]|B[3]):
    if K[0]!=(i,j):K[1]=K[0];K[0]=(i,j)
    Y[e<0][i][j]+=z*z
  return s
 def q(self,P,e,a,b):
  self.c+=1;s=v(P)*e
  if self.c>=self.n:return s
  if s>=b:return b
  if s>a:a=s
  L=c(P,e)
  L.sort(key=lambda x:o(x,None,None,self.Y,e))
  for x in L:
   w=-self.q(p(P,e,x),-e,-b,-a)
   if w>a:a=w
   if a>=b or self.c>=self.n:break
  return a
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
