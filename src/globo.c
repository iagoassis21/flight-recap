#include <math.h>
#include <stdint.h>
typedef const uint8_t* T;
static inline void bil(T t,int w,int h,float x,float y,int wrap,float*o){
 x-=.5f;y-=.5f;int x0=(int)floorf(x),y0=(int)floorf(y);float fx=x-x0,fy=y-y0;int x1=x0+1,y1=y0+1;
 if(wrap){x0=(x0%w+w)%w;x1=(x1%w+w)%w;}else{x0=x0<0?0:x0>=w?w-1:x0;x1=x1<0?0:x1>=w?w-1:x1;}
 y0=y0<0?0:y0>=h?h-1:y0;y1=y1<0?0:y1>=h?h-1:y1;
 T a=t+3*((long)y0*w+x0),b=t+3*((long)y0*w+x1),c=t+3*((long)y1*w+x0),d=t+3*((long)y1*w+x1);
 for(int k=0;k<3;k++)o[k]=(a[k]*(1-fx)+b[k]*fx)*(1-fy)+(c[k]*(1-fx)+d[k]*fx)*fy;}
static float LUTg[4096];static int ini=0;
/* Desenha o globo: um raio por pixel contra a esfera, com textura, luz e atmosfera.
   cam: eye(3) right(3) up(3) fwd(3) f cx cy ; mips: ptrs,w,h */
void render(uint8_t*im,int W,int H,const double*c,T*mp,const int*mw,int nm,T*bp,const int*bw,int nb,const double*bb){
 if(!ini){for(int i=0;i<4096;i++){float v=i/4095.f;v=powf(v,.80f)*1.16f;LUTg[i]=255*(v>1?1:v);}ini=1;}
 float ex=c[0],ey=c[1],ez=c[2],f=c[12],cx=c[13],cy=c[14];float ee=ex*ex+ey*ey+ez*ez-1,er=sqrtf(ee+1);
 float limb=sqrtf(ee)/er; /* cos do angulo do limbo */
 float lx=c[3]*-.45+c[6]*.55-c[9]*.70,ly=c[4]*-.45+c[7]*.55-c[10]*.70,lz=c[5]*-.45+c[8]*.55-c[11]*.70;
 float zoomed=f/(er-1); zoomed=(zoomed-900)/1400;zoomed=zoomed<0?0:zoomed>1?1:zoomed;
 for(int j=0;j<H;j++)for(int i=0;i<W;i++){
  float a=(i+.5f-cx)/f,b=-(j+.5f-cy)/f;
  float dx=c[9]+a*c[3]+b*c[6],dy=c[10]+a*c[4]+b*c[7],dz=c[11]+a*c[5]+b*c[8];
  float n=1/sqrtf(dx*dx+dy*dy+dz*dz);dx*=n;dy*=n;dz*=n;
  float B=ex*dx+ey*dy+ez*dz,D=B*B-ee;uint8_t*p=im+4*((long)j*W+i);p[3]=255;
  float bg[3]={20,12,9};
  /* distancia do raio ao centro */
  float m2=ee+1-B*B,m=sqrtf(m2>0?m2:0);
  if(B>=0){m=9;D=-1;}
  float cov=1; float px=er/f*1.1f; /* antialias na borda */
  if(m>1){float h=m-1;float g=expf(-h/.018f)*.95f+expf(-h/.07f)*.33f;if(B>=0)g=0;
   float q[3]={bg[0]+g*215,bg[1]+g*135,bg[2]+g*62};cov=1-(m-1)/px;
   if(cov<=0||B>=0){for(int k=0;k<3;k++)p[k]=q[k]>255?255:q[k];continue;}
   bg[0]=q[0];bg[1]=q[1];bg[2]=q[2];D=0;}
  else{float g=1;bg[0]=20+g*255;bg[1]=147;bg[2]=71;}
  float t=-B-sqrtf(D>0?D:0);float x=ex+t*dx,y=ey+t*dy,z=ez+t*dz;float r=1/sqrtf(x*x+y*y+z*z);x*=r;y*=r;z*=r;
  float mu=-(x*dx+y*dy+z*dz);if(mu<.02f)mu=.02f;
  float lon=atan2f(y,x)*57.29578f,lat=asinf(z)*57.29578f;
  float foot=t/f*57.29578f/sqrtf(mu); /* graus por pixel (media com inclinacao) */
  float lv=log2f(foot*mw[0]/360.f);if(lv<0)lv=0;if(lv>nm-1.001f)lv=nm-1.001f;int l0=(int)lv;float lf=lv-l0;
  float u=(lon+180)/360,v=(90-lat)/180,o[3],o2[3];
  bil(mp[l0],mw[2*l0],mw[2*l0+1],u*mw[2*l0],v*mw[2*l0+1],1,o);
  if(lf>.02f){bil(mp[l0+1],mw[2*l0+2],mw[2*l0+3],u*mw[2*l0+2],v*mw[2*l0+3],1,o2);for(int k=0;k<3;k++)o[k]+=(o2[k]-o[k])*lf;}
  if(lon>bb[0]&&lon<bb[1]&&lat>bb[2]&&lat<bb[3]&&foot<.05f){
   float e=fminf(fminf(lon-bb[0],bb[1]-lon),fminf(lat-bb[2],bb[3]-lat))/2;e=e>1?1:e;float s=(.05f-foot)/.015f;e*=s>1?1:s;
   float l=log2f(foot*bb[4]);int L=l<0?0:l>nb-1?nb-1:(int)(l+.5f);
   bil(bp[L],bw[2*L],bw[2*L+1],(lon-bb[0])/(bb[1]-bb[0])*bw[2*L],(bb[3]-lat)/(bb[3]-bb[2])*bw[2*L+1],0,o2);
   for(int k=0;k<3;k++)o[k]+=(o2[k]-o[k])*e;}
  float w=o[0]-o[2];w=w/40;w=w<0?0:w>1?1:w; /* agua */
  float df=x*lx+y*ly+z*lz;df=df<0?0:df;float sh=.60f+.46f*df;sh=sh*(1-zoomed)+1.0f*zoomed;
  float hx=lx-dx,hy=ly-dy,hz=lz-dz,hn=1/sqrtf(hx*hx+hy*hy+hz*hz);float sp=(x*hx+y*hy+z*hz)*hn;sp=sp>0?powf(sp,60)*.22f*w*(1-zoomed*.7f):0;
  float fr=1-mu;fr=fr*fr*fr*fr*.75f;
  for(int k=0;k<3;k++){int q=(int)(o[k]*16.05f);q=q<0?0:q>4095?4095:q;float g=LUTg[q]*sh;
   static const float at[3]={235,150,78};g+=(at[k]-g)*fr;g+=sp*(k==2?200:230);g=g*cov+bg[k]*(1-cov);p[k]=g>255?255:g<0?0:g;}
 }}
