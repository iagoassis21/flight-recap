#include <math.h>
/* Desenha os triangulos do aviao com z-buffer e cor interpolada. */
/* v: n*3 verts (x,y,z tela), c: n*3 cores, t: m*3 indices; out rgba float w*h*4, zb */
void ras(const float*v,const float*c,const int*t,int m,float*o,float*zb,int w,int h){
 for(int k=0;k<m;k++){const float*a=v+3*t[3*k],*b=v+3*t[3*k+1],*d=v+3*t[3*k+2];const float*ca=c+3*t[3*k],*cb=c+3*t[3*k+1],*cd=c+3*t[3*k+2];
  float A=(b[0]-a[0])*(d[1]-a[1])-(b[1]-a[1])*(d[0]-a[0]);if(fabsf(A)<1e-6f)continue;
  int x0=floorf(fminf(a[0],fminf(b[0],d[0]))),x1=ceilf(fmaxf(a[0],fmaxf(b[0],d[0]))),y0=floorf(fminf(a[1],fminf(b[1],d[1]))),y1=ceilf(fmaxf(a[1],fmaxf(b[1],d[1])));
  if(x0<0)x0=0;if(y0<0)y0=0;if(x1>w-1)x1=w-1;if(y1>h-1)y1=h-1;
  for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){float px=x+.5f,py=y+.5f;
   float u=((px-a[0])*(d[1]-a[1])-(py-a[1])*(d[0]-a[0]))/A,q=((b[0]-a[0])*(py-a[1])-(b[1]-a[1])*(px-a[0]))/A;
   if(u<-1e-4f||q<-1e-4f||u+q>1.0001f)continue;float z=a[2]+u*(b[2]-a[2])+q*(d[2]-a[2]);int i=y*w+x;if(z>=zb[i])continue;zb[i]=z;
   for(int j=0;j<3;j++)o[4*i+j]=ca[j]+u*(cb[j]-ca[j])+q*(cd[j]-ca[j]);o[4*i+3]=1;}}}
