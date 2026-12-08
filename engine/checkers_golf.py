def F(r,c):return 4*r+(c-(r%2==0))//2 if 0<=r<8 and 0<=c<8 else -1
W=[[[]for _ in range(32)]for _ in range(3)];J=[[]for _ in range(32)]
for s in range(32):
 r=s>>2;q=(s&3)*2+(r%2==0)
 for a,b in((-1,-1),(-1,1),(1,-1),(1,1)):
  t=F(r+a,q+b)
  if t>=0:W[2][s].append(t);W[a>0][s].append(t)
  l=F(r+2*a,q+2*b)
  if l>=0:J[s].append((l,t))
A=[100+(7-(s>>2))*4+(6 if s>>2==7 else 0)for s in range(32)]
U=[300+int((3-abs(3.5-((s&3)*2+(1-(s>>2)%2)))-abs(3.5-(s>>2)))*2)for s in range(32)]
def v(P):
 s=0
 for B,T,g in((P[0],A,1),(P[1],U,1),(P[2],A,-1),(P[3],U,-1)):
  while B:
   l=B&-B;B^=l;i=l.bit_length()-1;s+=g*T[i if g>0 else 31-i]
 return s
def s():
 a=b=c=d=0
 for i in range(32):
  r=i>>2
  if r<3:c|=1<<i
  elif r>4:a|=1<<i
 return a,b,c,d
def d(u,f,P,e,m,n,w,o):
 v=P[0]|P[1]|P[2]|P[3];p,q=(P[2],P[3])if e>0 else(P[0],P[1]);x=0
 for l,y in J[u]:
  if v>>l&1:continue
  z=1<<y
  if p&z:g,h=z,0
  elif q&z:g,h=0,z
  else:continue
  Q=list(P);i=(0 if e>0 else 2)+(1 if w else 0);Q[i]^=(1<<u)^(1<<l);j=2 if e>0 else 0;Q[j]&=~z;Q[j+1]&=~z;Q=tuple(Q)
  if(e>0 and l<4 or e<0 and l>27)and not w:o.append((f,l,m|g,n|h,1,w))
  else:d(l,f,Q,e,m|g,n|h,w,o)
  x=1
 if not x and(m|n):o.append((f,u,m,n,0,w))
def c(P,e):
 o=[];q=P[0]|P[1]if e>0 else P[2]|P[3];k=P[1]if e>0 else P[3]
 while q:
  l=q&-q;q^=l;z=l.bit_length()-1;d(z,z,P,e,0,0,bool(k&l),o)
 return o
def h(P,e):
 o=[];v=P[0]|P[1]|P[2]|P[3];q=P[0]if e>0 else P[2]
 while q:
  l=q&-q;q^=l;z=l.bit_length()-1
  for t in W[0 if e>0 else 1][z]:
   if not v>>t&1:o.append((z,t,0,0,t<4 if e>0 else t>27,0))
 q=P[1]if e>0 else P[3]
 while q:
  l=q&-q;q^=l;z=l.bit_length()-1
  for t in W[2][z]:
   if not v>>t&1:o.append((z,t,0,0,0,1))
 return o
def m(P,e):
 o=c(P,e)
 return o or h(P,e)
def p(P,e,v):
 f,t,m,n,r,w=v;Q=list(P);i=0 if e>0 else 2
 if w:Q[i+1]^=(1<<f)|(1<<t)
 elif r:Q[i]^=1<<f;Q[i+1]|=1<<t
 else:Q[i]^=(1<<f)|(1<<t)
 Q[2-i]&=~m;Q[3-i]&=~n
 return tuple(Q)
def o(v,t,K,Y,e):
 f,s,m,n,r,w=v
 if t and f==t[0]and s==t[1]:return-10**7
 if m|n:return-(m.bit_count()*100+n.bit_count()*300)*10
 if K and(f,s)in K:return-10**5
 return-Y[0 if e>0 else 1][f][s]
class E:
 def __init__(self,n=25000,d=16):
  self.n=n;self.d=d
 def r(self,P,e):
  self.c=0;self.T={};self.K=[[None,None]for _ in range(256)];self.Y=[[[0]*32 for _ in range(32)]for _ in range(2)]
  L=m(P,e)
  if not L:return None,-100000,0,0
  b,y=L[0],-10**9;g=0
  for z in range(2,self.d+1,2):
   if self.c>=self.n:break
   a=-10**9;B,S=None,-10**9;O=sorted(L,key=lambda x:o(x,None,None,self.Y,e));u=1
   for x in O:
    w=-self.f(p(P,e,x),-e,z-1,-10**9,-a,1)
    if self.c>=self.n:u=0;break
    if w>S:S,B=w,x
    if w>a:a=w
   if not u:break
   if B is not None:b,y=B,S;g=z
   if y>=99000 or y<=-99000:break
  return b,y,g,self.c
 def f(self,P,e,z,a,b,y):
  self.c+=1
  if self.c>=self.n:return v(P)*e
  k=P+(e,);t=None;H=self.T.get(k)
  if H:
   F,V,D,M=H
   if D>=z:
    if F==0:return V
    if F==1 and V>=b:return V
    if F==2 and V<=a:return V
   t=M
  if z<=0:return self.q(P,e,a,b)
  L=m(P,e)
  if not L:return-100000+y
  g=a;K=self.K[y]if y<256 else[None,None]
  L.sort(key=lambda x:o(x,t,K,self.Y,e))
  s=-10**9;B=None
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
    self.Y[0 if e>0 else 1][i][j]+=z*z
  return s
 def q(self,P,e,a,b):
  self.c+=1
  if self.c>=self.n:return v(P)*e
  s=v(P)*e
  if s>=b:return b
  if s>a:a=s
  L=c(P,e)
  L.sort(key=lambda x:o(x,None,None,self.Y,e))
  for x in L:
   w=-self.q(p(P,e,x),-e,-b,-a)
   if w>a:a=w
   if a>=b or self.c>=self.n:break
  return a
