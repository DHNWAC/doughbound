'use strict';
/* The stage: draws the kitchen and everyone in it with WebGL. The room comes from one render as three lights (fire, lamps,
   evening) and a depth picture, so the fire flickers for real, things pass in front of each other properly and Gino
   throws a shadow. js/puppets.js says who stands where; js/world.js tells the story. */
const Stage = (() => {
  if (typeof WORLD === 'undefined') return null;
  const V = WORLD.view, L = WORLD.light, P = WORLD.points;

  /* ---------- small matrices, stored by column ---------- */
  const M = {
    id: () => [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1],
    mul(a, b) { const o = new Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3]; return o; },
    all: (...m) => m.reduce(M.mul),
    move: (x, y, z) => [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, x, y, z, 1],
    size: (x, y = x, z = x) => [x, 0, 0, 0, 0, y, 0, 0, 0, 0, z, 0, 0, 0, 0, 1],
    rx(a) { const c = Math.cos(a), s = Math.sin(a); return [1, 0, 0, 0, 0, c, s, 0, 0, -s, c, 0, 0, 0, 0, 1]; },
    ry(a) { const c = Math.cos(a), s = Math.sin(a); return [c, 0, -s, 0, 0, 1, 0, 0, s, 0, c, 0, 0, 0, 0, 1]; },
    rz(a) { const c = Math.cos(a), s = Math.sin(a); return [c, s, 0, 0, -s, c, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]; },
    axes: (x, y, z, p) => [...x, 0, ...y, 0, ...z, 0, ...p, 1],
    at: (m, [x, y, z]) => [m[0] * x + m[4] * y + m[8] * z + m[12], m[1] * x + m[5] * y + m[9] * z + m[13], m[2] * x + m[6] * y + m[10] * z + m[14]],
  };

  /* ---------- shaders ---------- */
  const NOISE = `
  float h3(vec3 p){ p=fract(p*vec3(.1031,.1030,.0973)); p+=dot(p,p.yxz+33.33); return fract((p.x+p.y)*p.z); }
  float n3(vec3 p){ vec3 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z); }
  float h2(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); }`;
  const VIEW = `const float SE=${V.sin.toFixed(6)},CE=${V.cos.toFixed(6)},VM=${V.vmid.toFixed(4)},HW=${(V.w / 2).toFixed(2)},HH=${(V.h / 2).toFixed(2)},NEAR=${L.near.toFixed(1)},FAR=${L.far.toFixed(1)},DIST=${L.dist.toFixed(1)};`;
  const SHADOW = `
  uniform highp sampler2D uShadow; uniform mat4 uFireView;
  float fireSeen(vec3 p, float spread){
    vec4 q=uFireView*vec4(p,1.); if(q.w<=.05) return 1.; vec3 s=q.xyz/q.w*.5+.5; if(s.x<.0||s.x>1.||s.y<0.||s.y>1.) return 1.;
    float a=h2(gl_FragCoord.xy)*6.283, seen=0., mine=q.w;
    for(int i=0;i<10;i++){ float t=(float(i)+.5)/10.; vec2 o=vec2(cos(a+float(i)*2.399),sin(a+float(i)*2.399))*sqrt(t)*spread; float d=texture(uShadow,s.xy+o).r; seen+= d>=.999||d*24.>mine-.09 ? 1.:0.; }
    vec2 e=abs(s.xy-.5)*2.; return mix(seen/10.,1.,smoothstep(.8,1.,max(e.x,e.y))); }`;
  const SRC = {
    full: `#version 300 es
    out vec2 uv; void main(){ vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2); uv=p; gl_Position=vec4(p*2.-1.,0,1); }`,

    room: `#version 300 es
    precision highp float; in vec2 uv; out vec4 o; ${VIEW} ${NOISE}
    uniform sampler2D uFire,uLamps,uWindow,uDepth; uniform vec4 uMix; uniform float uTime,uPick,uPickAmt; uniform vec4 uBlob[6]; uniform float uBlobA[6]; uniform float uRain;
    ${SHADOW}
    vec3 dec(vec3 c){ return pow(c,vec3(${L.gamma.toFixed(2)}))*${L.top.toFixed(1)}; }
    vec4 far4(vec2 t){ vec4 d=texelFetch(uDepth,ivec2(t*vec2(textureSize(uDepth,0))),0); return d; }
    float streaks(vec2 q,float s,float sp,float len){ q.x+=q.y*.10; q*=vec2(s,s*len); float c=floor(q.x); q.y+=uTime*sp*(.85+.4*h2(vec2(c,3.)))+h2(vec2(c,7.))*37.; float r=floor(q.y); vec2 f=fract(q); float on=step(.72,h2(vec2(c,r))); float x=abs(f.x-.5-.3*(h2(vec2(r,c))-.5)); return on*smoothstep(.13,.0,x)*smoothstep(0.,.55,f.y)*smoothstep(1.,.8,f.y); }
    void main(){
      vec2 t=vec2(uv.x,1.-uv.y); vec4 dd=far4(t); float q=(dd.r*255.*16.+dd.g*255./16.)/4095.; float d=NEAR+q*(FAR-NEAR), id=floor(dd.b*255./20.+.5);
      vec2 s=vec2((uv.x-.5)*2.*HW,(uv.y-.5)*2.*HH); float b=d-DIST; vec3 p=vec3(s.x, s.y*SE+b*CE, VM/CE+s.y*CE-b*SE);
      float outside=step(.42,p.y); vec2 tt=t; float wz=(s.y+VM)/CE;
      if(outside>.5&&wz<2.72){ float w=n3(vec3(s*vec2(5.,16.),uTime*2.2))-.5; tt.x+=w*.0045*uRain; tt.y+=(n3(vec3(s*vec2(9.,20.),uTime*3.+9.))-.5)*.003*uRain; }
      vec3 F=dec(texture(uFire,tt).rgb), A=dec(texture(uLamps,tt).rgb), W=dec(texture(uWindow,tt).rgb);
      float seen=1.; if(outside<.5&&F.r>.012) seen=fireSeen(p,.012+.010*length(p-vec3(${P.mouth.map((x) => x.toFixed(3)).join(',')})));
      float flick=uMix.x*(1.+.05*sin(p.x*.9+uTime*5.3)*sin(p.y*.8-uTime*3.7));
      float occ=1.; if(outside<.5) for(int i=0;i<6;i++){ vec3 e=p-uBlob[i].xyz; float r=uBlob[i].w; if(r>0.) occ*=1.-uBlobA[i]*exp(-dot(e.xy,e.xy)/(r*r))*smoothstep(.35,.0,abs(e.z)); }
      vec3 c=F*flick*mix(.22,1.,seen)*mix(1.,occ,.55)+A*uMix.y*occ+W*uMix.z*mix(1.,occ,.8);
      if(id>0.&&abs(id-uPick)<.5){ c=c*(1.+.75*uPickAmt)+vec3(.050,.026,.008)*uPickAmt; }
      if(outside>.5){
        float r=streaks(s,3.1,3.6,.36)*.55+streaks(s+3.7,5.2,4.4,.30)*.4+streaks(s+9.1,8.5,5.,.26)*.28;
        vec2 lp=s-vec2(-1.5,3.09); float lamp=1./(1.+7.*dot(lp,lp)); vec3 rc=vec3(.17,.24,.42)*.55+vec3(1.,.55,.2)*lamp*1.5;
        float mist=n3(vec3(s*vec2(.7,1.2)+vec2(uTime*.05,0.),uTime*.06))*.5+.25; c+=vec3(.040,.052,.10)*mist*smoothstep(4.6,2.0,wz)*uRain+vec3(.55,.27,.08)*lamp*lamp*.35;
        c+=r*rc*uRain;
        if(wz<2.62){ vec2 g=s*vec2(4.6,13.); vec2 c0=floor(g); float k=h2(c0), ph=fract(uTime*(.9+.5*k)+k*9.); vec2 f=(fract(g)-.5-.5*(vec2(h2(c0+3.),h2(c0+5.))-.5)); float rr=length(f); c+=vec3(.20,.26,.42)*.9*smoothstep(.09,.0,abs(rr-ph*.46))*(1.-ph)*step(.35,k)*uRain; }
      }
      o=vec4(c,1.); gl_FragDepth=clamp((d-NEAR)/(FAR-NEAR),0.,1.);
    }`,

    /* anything that moves: bent by the body, turned and put on the floor */
    clayV: `#version 300 es
    precision highp float; ${VIEW}
    layout(location=0) in vec3 aP; layout(location=1) in vec3 aN; layout(location=2) in vec4 aC; layout(location=3) in float aX;
    uniform vec3 uLo,uSize; uniform mat4 uPre,uWorld; uniform float uBend; uniform vec2 uLean; uniform vec4 uHead; uniform vec3 uSq; uniform vec4 uStand; uniform mat4 uFireView; uniform float uShadowPass,uFlop;
    out vec3 vP,vN,vO; out vec4 vC; out float vX; out vec2 vU;
    mat3 rx(float a){float c=cos(a),s=sin(a);return mat3(1,0,0,0,c,s,0,-s,c);} mat3 ry(float a){float c=cos(a),s=sin(a);return mat3(c,0,-s,0,1,0,s,0,c);} mat3 rz(float a){float c=cos(a),s=sin(a);return mat3(c,s,0,-s,c,0,0,0,1);}
    void main(){
      vec3 p=aP*uSize+uLo, n=aN; vO=p; vU=p.xy; p.z+=uFlop*dot(p.xy,p.xy); p=(uPre*vec4(p,1.)).xyz; n=mat3(uPre)*n;
      if(uBend>.5){
        float w=smoothstep(.9,1.5,p.z); vec3 c=vec3(0,0,1.1); mat3 H=rz(uHead.z*w)*ry(uHead.y*w)*rx(uHead.x*w); p=c+H*(p-c); n=H*n;
        float jz=(p.z-.62)/.42, j=1.+uHead.w*exp(-jz*jz); p.xy*=j; p*=uSq; n/=uSq; float z=clamp(p.z,0.,3.); p.xy+=uLean.xy*pow(z/1.7,1.7); n.z-=dot(uLean.xy,n.xy)*pow(z/1.7,.7);
      }
      vec4 q=uWorld*vec4(p,1.); vN=mat3(uWorld)*n; vP=q.xyz; vC=aC; vX=aX;
      if(uShadowPass>.5){ gl_Position=uFireView*q; return; }
      float u,v,d;
      if(uStand.w>.5){ u=q.x; v=uStand.y+(q.y-uStand.x)*${Math.sin(0.2443).toFixed(5)}+q.z*${Math.cos(0.2443).toFixed(5)}; d=uStand.z+(q.y-uStand.x)*.97; vP.z+=1.9; }
      else { u=q.x; v=q.y*SE+q.z*CE; d=DIST+q.y*CE-(q.z-VM/CE)*SE; }
      gl_Position=vec4(u/HW,(v-VM)/HH,(d-NEAR)/(FAR-NEAR)*2.-1.,1.);
    }`,
    dark: `#version 300 es
    precision highp float; void main(){ gl_FragDepth=clamp(1./gl_FragCoord.w/24.,0.,1.); }`,
    clay: `#version 300 es
    precision highp float; in vec3 vP,vN,vO; in vec4 vC; in float vX; in vec2 vU; out vec4 o; ${VIEW} ${NOISE}
    uniform vec4 uTint; uniform vec4 uMat; uniform float uTime,uBlush,uOutside,uFireAmt,uGlow; uniform float uPie,uCook,uPop; uniform sampler2D uPieA,uPieB;
    ${SHADOW}
    vec3 lin(vec3 c){ return pow(c,vec3(2.2)); }
    float bump(vec3 p){ return n3(p*8.)*.68+n3(p*27.)*.32; }
    void main(){
      vec3 alb=lin(vC.rgb); float ao=vC.a, soft=uMat.x, rough=uMat.y, spec=uMat.z;
      if(uTint.a>.0) alb=mix(alb,uTint.rgb*(.55+.6*dot(vC.rgb,vec3(.33))),uTint.a);
      if(uPie>.5){ vec2 t=vec2(.5+vU.x*.482,.508-vU.y*.4437); vec4 a=texture(uPieA,t), b=texture(uPieB,t); vec4 c=mix(a,b,uPop); vec3 k=lin(c.rgb/max(c.a,.001)); float g=dot(k,vec3(.3,.6,.1));
        float edge_=smoothstep(.70,.82,length(vU))*(1.-uCook); vec3 raw=mix(vec3(g),k,.72)*1.22+vec3(.02,.016,.008); raw=mix(raw,vec3(.80,.60,.36),edge_*.92); k=mix(raw,k*1.06,uCook); alb=mix(vec3(.72,.52,.30),k,smoothstep(.35,.75,c.a)); ao=1.; if(vN.z<-.1&&uPie<1.5) alb=vec3(.42,.27,.13); }
      alb=mix(alb,vec3(.80,.16,.09),vX*uBlush);
      vec3 N=vN/max(length(vN),1e-4); float e=.022; vec3 q=vO*(uPie>.5?.4:1.); float h=bump(q); vec3 g=(vec3(bump(q+vec3(e,0,0)),bump(q+vec3(0,e,0)),bump(q+vec3(0,0,e)))-h)/e; N=N-(g-N*dot(g,N))*uMat.w; N/=max(length(N),1e-4); alb*=.90+.2*h;
      vec3 E=uOutside>.5?vec3(0,-.97,.24):vec3(0,-CE,SE); vec3 c=vec3(0);
      /* the evening's soft light: plum from the room, a little warmer from the floor */
      float up=N.z*.5+.5; vec3 amb=mix(vec3(.105,.045,.026),vec3(.070,.058,.095),up)*1.25; amb+=vec3(.09,.055,.03)*max(0.,-N.y); c+=alb*amb*ao;
      /* the fire */
      vec3 fp=vec3(${[P.mouth[0] + 0.12, P.mouth[1] - 0.25, P.mouth[2] + 0.05].map((x) => x.toFixed(3)).join(',')}); vec3 l=fp-vP; float d2=dot(l,l); l/=sqrt(d2); float nl=dot(N,l), dl=clamp((nl+soft)/(1.+soft),0.,1.); dl*=dl*(3.-2.*dl)*.35+.65; float seen=fireSeen(vP+N*.05,.02);
      vec3 fc=vec3(1.,.40,.11)*uFireAmt*(14./(d2+6.5)); if(uOutside>.5) fc*=.25; float edge=smoothstep(.45,.0,abs(nl))*soft; c+=alb*fc*dl*mix(.12,1.,seen)*mix(1.,ao,.55)+alb*fc*vec3(.9,.18,.05)*edge*.35*ao;
      vec3 hv=normalize(l+E); float sp=pow(max(dot(N,hv),0.),mix(90.,10.,rough))*spec; c+=fc*sp*seen*ao*.5;
      /* the lamp over the bench, the lamps on the wall, the candle */
      vec3 bp=vec3(-.1,-5.6,7.6)-vP; float bd=dot(bp,bp); bp/=sqrt(bd); float cone=smoothstep(.80,.97,dot(bp,vec3(0.,-.09,.995)))*.75+.25; vec3 bc=vec3(1.,.60,.26)*(21./(bd+6.))*cone; if(uOutside>.5){ bp=normalize(vec3(.1,-.75,.65)); bc=vec3(1.,.60,.30)*.55; } float bn=dot(N,bp); c+=alb*bc*clamp((bn+soft*.7)/(1.+soft*.7),0.,1.)*mix(.45,1.,ao); hv=normalize(bp+E); c+=bc*pow(max(dot(N,hv),0.),mix(110.,12.,rough))*spec*ao*.6;
      vec3 kl=normalize(vec3(-.70,-.55,.42)); c+=alb*vec3(.62,.27,.09)*pow(clamp((dot(N,kl)+.25)/1.25,0.,1.),1.4)*ao*(uOutside>.5?.35:1.);
      vec3 cp=vec3(6.13,-7.12,2.0)-vP; float cd=dot(cp,cp); c+=alb*vec3(1.,.42,.12)*(1.5/(cd+.5))*max(dot(N,cp/sqrt(cd)),0.)*(1.-uOutside);
      /* the blue of the rain on whatever turns to the window */
      vec3 wp=(uOutside>.5?vP+vec3(-.8,2.,1.4):vec3(.3,.9,3.7))-vP; float wd=dot(wp,wp); wp/=sqrt(wd); float wn=clamp((dot(N,wp)+.25)/1.25,0.,1.); vec3 wc=vec3(.24,.36,.72)*(uOutside>.5?.75:5.5/(wd+3.5)); c+=alb*wc*wn*ao; float rim=pow(clamp(1.-dot(N,E),0.,1.),3.); c+=wc*rim*max(dot(N,wp)+.25,0.)*.38*ao; c+=(fc.r*vec3(1.,.50,.20))*rim*max(nl+.3,0.)*.26*seen*ao;
      if(uOutside>.5){ vec3 ln=normalize(vec3(-1.5-vP.x,1.6,.9)); c+=alb*vec3(1.,.5,.16)*max(dot(N,ln),0.)*.9*ao; c+=vec3(1.,.5,.16)*rim*max(dot(N,ln)+.2,0.)*.5; }
      c+=alb*uGlow;
      if(!(dot(c,vec3(1.))<1e4)) c=alb*.2; o=vec4(clamp(c,0.,60.),1.);
    }`,

    fireV: `#version 300 es
    precision highp float; ${VIEW} uniform vec4 uBox; uniform vec3 uAt; out vec2 q; void main(){ vec2 c=vec2(gl_VertexID&1,(gl_VertexID>>1)&1); q=c; float u=uAt.x+(c.x-.5)*uBox.x, v=uAt.y*SE+uAt.z*CE+(c.y-uBox.z)*uBox.y; float d=DIST+uAt.y*CE-(uAt.z-VM/CE)*SE-uBox.w; gl_Position=vec4(u/HW,(v-VM)/HH,(d-NEAR)/(FAR-NEAR)*2.-1.,1.); }`,
    fire: `#version 300 es
    precision highp float; in vec2 q; out vec4 o; ${NOISE} uniform float uTime,uAmt,uKind; uniform sampler2D uDepth; uniform vec2 uRes;
    void main(){
      if(uKind>.5){ vec2 p=(q-vec2(.5,.18))*vec2(2.6,1.25); p.x+=(.10*sin(uTime*5.1)+.07*sin(uTime*8.7+1.))*p.y*1.3; float r=.30*(1.-smoothstep(.0,.82,p.y))*smoothstep(-.16,.12,p.y); float a=smoothstep(r,r*.35,abs(p.x))*step(.001,r); o=vec4(mix(vec3(3.4,1.05,.18),vec3(5.,3.2,1.3),a)*a,a*.6); return; }
      vec2 p=vec2((q.x-.5)*2.15,q.y*1.05); float t=uTime;
      float big=n3(vec3(p.x*1.7,p.y*1.5-t*1.5,t*.25))-.5, mid=n3(vec3(p.x*4.2+3.,p.y*3.2-t*2.7,t*.4))-.5, fine=n3(vec3(p.x*9.,p.y*6.5-t*4.4,t*.6))-.5;
      float x=p.x+(big*.75+mid*.30)*smoothstep(.0,.9,p.y); float tongue=n3(vec3(x*3.4,t*.85,7.)); float H=(.20+.95*tongue)*(1.-.75*x*x)*(.85+.15*sin(t*2.3+x*4.));
      float v=1.-p.y/max(H,.05)+(mid*.75+fine*.55)*smoothstep(0.,.5,p.y); float a=smoothstep(.0,.38,v)*smoothstep(1.,.72,abs(x))*smoothstep(-.01,.05,p.y);
      float heat=clamp(v*.80-.22*abs(x)+fine*.30,0.,1.)*a;
      if(uKind<-.5){ /* the tongues in front: each one its own height, bending as it rises */
        a=0.; heat=0.; for(int i=0;i<6;i++){ float f=float(i); float cx=-.62+.25*f+.05*sin(t*1.7+f*2.1), hh=(.50+.36*h2(vec2(f,2.)))*(1.-.40*abs(cx+.1))*(1.+.22*sin(t*(3.1+1.6*h2(vec2(f,5.)))+f*1.7)+.12*sin(t*7.9+f*3.)); float y=p.y/hh, w=.20+.07*h2(vec2(f,9.));
          float bx=(n3(vec3(f*7.,p.y*3.4-t*2.6,t*.5))-.5)*.60*y+.07*sin(p.y*8.-t*6.+f*2.)*y; float xx=(p.x-cx-bx)/w; float s=pow(max(1.-y,0.),.62)*(1.-.45*exp(-y*7.))-abs(xx); float k=smoothstep(.0,.30,s); a=max(a,k); heat=max(heat,clamp(s*1.25-.25*y,0.,1.)*k); }
        a*=smoothstep(0.,.06,p.y)*.75+.25; }
      vec3 c=mix(vec3(.55,.035,.002),vec3(1.25,.21,.008),smoothstep(.05,.40,heat)); c=mix(c,vec3(1.9,.62,.045),smoothstep(.38,.68,heat)); c=mix(c,vec3(2.4,1.25,.22),smoothstep(.68,.95,heat));
      /* where the arch cuts in front of the fire the edge is softened, a pixel at a time */
      float seen=0.; vec2 sz=vec2(textureSize(uDepth,0)); for(int i=0;i<4;i++){ vec2 o2=vec2(i<2?-.7:.7,(i&1)==0?-.7:.7); vec4 k=texelFetch(uDepth,ivec2(vec2(gl_FragCoord.x+o2.x,uRes.y-gl_FragCoord.y-o2.y)/uRes*sz),0); seen+=step(gl_FragCoord.z,(k.r*255.*16.+k.g*255./16.)/4095.); }
      o=vec4(c*a,a*.72)*uAmt*seen*.25;
    }`,

    bitV: `#version 300 es
    precision highp float; ${VIEW} layout(location=0) in vec3 aP; layout(location=1) in vec4 aQ; layout(location=2) in vec4 aC; out vec3 q; out vec4 c;
    void main(){ vec2 k=vec2(gl_VertexID&1,(gl_VertexID>>1)&1)*2.-1.; float s=sin(aQ.y),w=cos(aQ.y); vec2 r=vec2(k.x*w-k.y*s,k.x*s+k.y*w)*aQ.x; q=vec3(k,aQ.z); c=aC; gl_Position=vec4((aP.x+r.x)/HW,(aP.y+r.y-VM)/HH,(aP.z-NEAR)/(FAR-NEAR)*2.-1.,1.); }`,
    bit: `#version 300 es
    precision highp float; in vec3 q; in vec4 c; out vec4 o;
    void main(){ float r=length(q.xy),a; vec3 k=c.rgb;
      if(q.z<.5) a=smoothstep(1.,.0,r)*smoothstep(1.,.2,r);                       /* steam, flour, mist */
      else if(q.z<1.5) a=smoothstep(1.,.1,r)*(1.+3.*smoothstep(.45,.0,r));        /* sparks */
      else if(q.z<2.5){ vec2 p=q.xy*vec2(1.12,1.12)+vec2(0,.12); float x=abs(p.x); float d=p.x*p.x+(p.y*1.12-sqrt(x)*.72)*(p.y*1.12-sqrt(x)*.72)-.62; a=smoothstep(.06,-.06,d); k*=.85+.5*smoothstep(.55,.0,length(q.xy-vec2(-.3,.35))); } /* hearts */
      else if(q.z<3.5){ a=smoothstep(.55,.0,abs(q.x)*6.)*smoothstep(1.,.2,abs(q.y)); } /* a falling drop */
      else if(q.z<4.5){ float s=pow(abs(q.x),.55)+pow(abs(q.y),.55); a=smoothstep(1.,.72,s); }  /* twinkle */
      else { a=smoothstep(1.,.86,r); k*=.6+.55*smoothstep(1.2,.0,length(q.xy-vec2(-.35,.45))); }   /* a crumb of topping */
      a*=abs(c.a); o=c.a<0.?vec4(k*a,0.):vec4(k*a,a); }`,

    down: `#version 300 es
    precision highp float; in vec2 uv; out vec4 o; uniform sampler2D uT; uniform vec2 uPx; uniform float uFirst; void main(){ vec3 c=vec3(0); float w=0.; for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++){ float k=(x==0?2.:1.)*(y==0?2.:1.); vec3 t=texture(uT,uv+vec2(x,y)*uPx*1.2).rgb; if(!(dot(t,vec3(1.))<1e4)) t=vec3(0.); if(uFirst>.5){ float l=dot(t,vec3(.45,.45,.10)); t=t*max(l-.80,0.)/max(l,.001); t*=2.2/(2.2+l); } c+=t*k; w+=k; } o=vec4(c/w,1.); }`,
    up: `#version 300 es
    precision highp float; in vec2 uv; out vec4 o; uniform sampler2D uT; uniform vec2 uPx; uniform float uAmt; void main(){ vec3 c=texture(uT,uv).rgb*4.; for(int i=0;i<8;i++){ float a=float(i)*.7854; c+=texture(uT,uv+vec2(cos(a),sin(a))*uPx*1.5).rgb; } o=vec4(c/12.*uAmt,1.); }`,
    look: `#version 300 es
    precision highp float; in vec2 uv; out vec4 o; uniform sampler2D uT,uB; uniform float uTime; ${NOISE}
    vec3 film(vec3 x){ x=max(x,0.)*.72; return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.); }
    void main(){ vec3 c=texture(uT,uv).rgb; if(!(dot(c,vec3(1.))<1e4)) c=texture(uT,uv+vec2(.002,0.)).rgb; c+=texture(uB,uv).rgb; vec2 e=vec2((uv.x-.47)*1.12,(uv.y-.5)*1.1); float d=length(e); c*=1.-.60*pow(clamp((d-.28)/.5,0.,1.),1.6); float l=dot(c,vec3(.2126,.7152,.0722)); c+=exp(-l*9.)*vec3(.0045,.0028,.0085);
      c=film(mat3(.90,.04,.03,.07,.92,.09,.03,.04,.88)*c); float g=dot(c,vec3(.2126,.7152,.0722)); c=g+(c-g)*1.12; c=pow(clamp(c,0.,1.),vec3(1./2.2)); c+=(h2(gl_FragCoord.xy+fract(uTime)*61.)-.5)*.016; o=vec4(c,1.); }`,
  };

  function make(canvas) {
    const gl = canvas.getContext('webgl2', { antialias: false, alpha: false, depth: false, powerPreference: 'high-performance', preserveDrawingBuffer: true });
    if (!gl || !(gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float'))) return null;
    const program = (v, f) => {
      const p = gl.createProgram();
      for (const [t, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const h = gl.createShader(t); gl.shaderSource(h, s); gl.compileShader(h); if (!gl.getShaderParameter(h, gl.COMPILE_STATUS)) throw new Error('stage: ' + gl.getShaderInfoLog(h)); gl.attachShader(p, h); }
      gl.linkProgram(p);
      if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('stage: ' + gl.getProgramInfoLog(p));
      const u = {};
      for (let i = 0, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i < n; i++) { const k = gl.getActiveUniform(p, i).name.replace('[0]', ''); u[k] = gl.getUniformLocation(p, k); }
      return { p, u };
    };
    const pr = { room: program(SRC.full, SRC.room), clay: program(SRC.clayV, SRC.clay), dark: program(SRC.clayV, SRC.dark), fire: program(SRC.fireV, SRC.fire), bit: program(SRC.bitV, SRC.bit), down: program(SRC.full, SRC.down), up: program(SRC.full, SRC.up), look: program(SRC.full, SRC.look) };
    const empty = gl.createVertexArray();

    /* ---------- pictures ---------- */
    const texture = (src, exact) => {
      const t = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, t);
      gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, !exact);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, src);
      const f = exact === 'point' ? gl.NEAREST : gl.LINEAR;
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, exact ? f : gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, f);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      if (!exact) gl.generateMipmap(gl.TEXTURE_2D);
      return t;
    };
    const light = {};
    let ready = false;
    const loading = Promise.all(Object.entries(KITCHEN_LIGHT).map(async ([k, src]) => { const i = new Image(); i.src = src; await i.decode(); light[k] = texture(i, k === 'depth' ? 'point' : 'smooth'); })).then(() => { ready = true; });

    /* ---------- shapes ---------- */
    const attr = (loc, data, n, type, norm) => { const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW); gl.enableVertexAttribArray(loc); return b; };
    function unpack(file) {
      const raw = Uint8Array.from(atob(file.bytes), (c) => c.charCodeAt(0)).buffer, out = {};
      for (const [k, m] of Object.entries(file.parts)) {
        const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
        let at = m.at; const take = (n) => raw.slice(at, (at += n));
        attr(0, take(m.nv * 6)); gl.vertexAttribPointer(0, 3, gl.UNSIGNED_SHORT, true, 6, 0);
        attr(1, take(m.nv * 3)); gl.vertexAttribPointer(1, 3, gl.BYTE, true, 3, 0);
        attr(2, take(m.nv * 5)); gl.vertexAttribPointer(2, 4, gl.UNSIGNED_BYTE, true, 5, 0); gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 1, gl.UNSIGNED_BYTE, true, 5, 4);
        gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, take(m.ni * 2), gl.STATIC_DRAW);
        out[k] = { vao, n: m.ni, lo: m.lo, size: m.size };
      }
      gl.bindVertexArray(null);
      return out;
    }
    /* a grid of points whose places are worked out by the page: arms, mouths, pizzas, dough */
    function grid(nu, nv, wrap) {
      const vao = gl.createVertexArray(), pos = new Float32Array(nu * nv * 3), nor = new Float32Array(nu * nv * 3), col = new Uint8Array(nu * nv * 5).fill(255), ix = [];
      for (let i = 0; i < nu * nv; i++) col[i * 5 + 4] = 0;
      for (let i = 0; i < nu - 1; i++) for (let j = 0; j < (wrap ? nv : nv - 1); j++) { const a = i * nv + j, b = i * nv + ((j + 1) % nv), c = a + nv, d = b + nv; ix.push(a, b, c, b, d, c); }
      gl.bindVertexArray(vao);
      const bp = attr(0, pos); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0); const bn = attr(1, nor); gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 0, 0); const bc = attr(2, col); gl.vertexAttribPointer(2, 4, gl.UNSIGNED_BYTE, true, 5, 0); gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 1, gl.UNSIGNED_BYTE, true, 5, 4);
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(ix), gl.STATIC_DRAW); gl.bindVertexArray(null);
      const send = (b, d) => { gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, d, gl.DYNAMIC_DRAW); };
      return { vao, n: ix.length, lo: [0, 0, 0], size: [1, 1, 1], nu, nv, pos, nor, col,
        /* smooth normals from the neighbours */
        done(colours) {
          for (let i = 0; i < nu; i++) for (let j = 0; j < nv; j++) {
            const q = (a, b) => (Math.max(0, Math.min(nu - 1, a)) * nv + (wrap ? (b + nv) % nv : Math.max(0, Math.min(nv - 1, b)))) * 3, a = q(i - 1, j), b = q(i + 1, j), c = q(i, j - 1), d = q(i, j + 1), k = (i * nv + j) * 3;
            const ux = pos[b] - pos[a], uy = pos[b + 1] - pos[a + 1], uz = pos[b + 2] - pos[a + 2], vx = pos[d] - pos[c], vy = pos[d + 1] - pos[c + 1], vz = pos[d + 2] - pos[c + 2];
            const x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx, l = (Math.hypot(x, y, z) || 1) * -1;
            nor[k] = x / l; nor[k + 1] = y / l; nor[k + 2] = z / l;
          }
          send(bp, pos); send(bn, nor); if (colours) send(bc, col);
        } };
    }

    /* ---------- where the light of the fire comes from ---------- */
    const eye = [P.mouth[0] - 0.05, P.mouth[1] + 0.1, P.mouth[2] + 0.12], aim = [0.42, -0.86, -0.28];
    const fireView = (() => {
      const n = (v) => { const l = Math.hypot(...v); return v.map((x) => x / l); }, cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
      const f = n(aim), s = n(cross(f, [0, 0, 1])), u = cross(s, f), k = 1 / 2.2, near = 0.15, far = 24;
      const view = [s[0], u[0], -f[0], 0, s[1], u[1], -f[1], 0, s[2], u[2], -f[2], 0, -dot(s, eye), -dot(u, eye), dot(f, eye), 1];
      return M.mul([k, 0, 0, 0, 0, k, 0, 0, 0, 0, -(far + near) / (far - near), -1, 0, 0, (-2 * far * near) / (far - near), 0], view);
    })();

    /* ---------- what is drawn into ---------- */
    const SH = 1024, shadowTex = gl.createTexture(), shadowBuf = gl.createFramebuffer();
    gl.bindTexture(gl.TEXTURE_2D, shadowTex); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.DEPTH_COMPONENT24, SH, SH);
    for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.NEAREST], [gl.TEXTURE_MAG_FILTER, gl.NEAREST], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
    gl.bindFramebuffer(gl.FRAMEBUFFER, shadowBuf); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, shadowTex, 0);
    let W = 0, H = 0, scene = null, plain = null, chain = [];
    const target = (w, h) => { const t = gl.createTexture(), f = gl.createFramebuffer(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA16F, w, h); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); return { t, f, w, h }; };
    function resize(w, h) {
      if (w === W && h === H) return;
      for (const x of [plain, ...chain]) if (x) { gl.deleteTexture(x.t); gl.deleteFramebuffer(x.f); }
      if (scene) { gl.deleteFramebuffer(scene.f); gl.deleteRenderbuffer(scene.c); gl.deleteRenderbuffer(scene.d); }
      W = canvas.width = w; H = canvas.height = h;
      const f = gl.createFramebuffer(), c = gl.createRenderbuffer(), d = gl.createRenderbuffer(), n = Math.min(4, gl.getParameter(gl.MAX_SAMPLES));
      gl.bindRenderbuffer(gl.RENDERBUFFER, c); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, n, gl.RGBA16F, w, h);
      gl.bindRenderbuffer(gl.RENDERBUFFER, d); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, n, gl.DEPTH_COMPONENT24, w, h);
      gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, c); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, d);
      scene = { f, c, d }; plain = target(w, h); chain = [];
      for (let i = 0, a = w >> 1, b = h >> 1; i < 6 && b > 8; i++, a >>= 1, b >>= 1) chain.push(target(a, b));
    }

    const bitBuf = gl.createBuffer(), bitVao = gl.createVertexArray(); let bitData = new Float32Array(400 * 11);
    gl.bindVertexArray(bitVao); gl.bindBuffer(gl.ARRAY_BUFFER, bitBuf); gl.bufferData(gl.ARRAY_BUFFER, bitData, gl.DYNAMIC_DRAW);
    for (const [loc, n, off] of [[0, 3, 0], [1, 4, 12], [2, 4, 28]]) { gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, n, gl.FLOAT, false, 44, off); gl.vertexAttribDivisor(loc, 1); }
    gl.bindVertexArray(null);
    const blank = (() => { const c = document.createElement('canvas'); c.width = c.height = 2; return texture(c); })();
    const bind = (unit, t, loc) => { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, t); gl.uniform1i(loc, unit); };
    const NONE = [0, 0, 0, 0], ONE = [1, 1, 1];

    function things(p, list, dark) {
      const u = p.u;
      gl.uniformMatrix4fv(u.uFireView, false, fireView); gl.uniform1f(u.uShadowPass, dark ? 1 : 0);
      for (const t of list) {
        if (dark && (t.stand || t.noShadow)) continue;
        const b = t.body;
        gl.uniform3fv(u.uLo, t.mesh.lo); gl.uniform3fv(u.uSize, t.mesh.size); gl.uniformMatrix4fv(u.uPre, false, t.pre || M.id()); gl.uniformMatrix4fv(u.uWorld, false, t.world);
        gl.uniform1f(u.uBend, b ? 1 : 0); gl.uniform1f(u.uFlop, t.flop || 0);
        if (b) { gl.uniform2fv(u.uLean, b.lean); gl.uniform4fv(u.uHead, b.head); gl.uniform3fv(u.uSq, b.sq); }
        gl.uniform4fv(u.uStand, t.stand || NONE);
        if (!dark) {
          gl.uniform4fv(u.uTint, t.tint || NONE); gl.uniform4fv(u.uMat, t.mat || Stage.mats.clay); gl.uniform1f(u.uBlush, t.blush || 0); gl.uniform1f(u.uOutside, t.stand ? 1 : 0); gl.uniform1f(u.uGlow, t.glow || 0);
          gl.uniform1f(u.uPie, t.pie ? t.pie.kind || 1 : 0);
          if (t.pie) { gl.uniform1f(u.uCook, t.pie.cook || 0); gl.uniform1f(u.uPop, t.pie.mix ?? 1); bind(1, t.pie.a || blank, u.uPieA); bind(2, t.pie.b || blank, u.uPieB); }
        }
        gl.bindVertexArray(t.mesh.vao); gl.drawElements(gl.TRIANGLES, t.mesh.n, gl.UNSIGNED_SHORT, 0);
      }
    }

    /* list: things to draw; o: {time, fire, blobs, bits, pick, pickAmt, rain} */
    function frame(list, o) {
      if (!ready) return false;
      gl.disable(gl.BLEND); gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.depthFunc(gl.LEQUAL);
      gl.bindFramebuffer(gl.FRAMEBUFFER, shadowBuf); gl.viewport(0, 0, SH, SH); gl.clear(gl.DEPTH_BUFFER_BIT); gl.useProgram(pr.dark.p); things(pr.dark, list, true);
      gl.bindFramebuffer(gl.FRAMEBUFFER, scene.f); gl.viewport(0, 0, W, H); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      let u = pr.room.u; gl.useProgram(pr.room.p); gl.bindVertexArray(empty);
      bind(0, shadowTex, u.uShadow); bind(1, light.fire, u.uFire); bind(2, light.lamps, u.uLamps); bind(3, light.window, u.uWindow); bind(4, light.depth, u.uDepth);
      gl.uniformMatrix4fv(u.uFireView, false, fireView); gl.uniform4f(u.uMix, o.fire * 0.60, 0.92, 0.62, 0); gl.uniform1f(u.uTime, o.time); gl.uniform1f(u.uPick, o.pick || 0); gl.uniform1f(u.uPickAmt, o.pickAmt || 0); gl.uniform1f(u.uRain, 1);
      const bl = new Float32Array(24), ba = new Float32Array(6); o.blobs.slice(0, 6).forEach((b, i) => { bl.set(b.slice(0, 4), i * 4); ba[i] = b[4]; }); gl.uniform4fv(u.uBlob, bl); gl.uniform1fv(u.uBlobA, ba);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      /* the flames, then the candle */
      u = pr.fire.u; gl.useProgram(pr.fire.p); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false); gl.uniform1f(u.uTime, o.time);
      const flame = (at, w, h, foot, near, kind, amt) => { gl.uniform3fv(u.uAt, at); gl.uniform4f(u.uBox, w, h, foot, near); gl.uniform1f(u.uKind, kind); gl.uniform1f(u.uAmt, amt); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); };
      gl.disable(gl.DEPTH_TEST); bind(0, light.depth, u.uDepth); gl.uniform2f(u.uRes, W, H);
      flame([P.hearth[0] - 0.05, P.hearth[1] - 0.05, P.hearth[2]], 1.6, 1.0, 0.0, 0.05, 0, o.fire * 0.5);
      flame([P.hearth[0] - 0.12, P.hearth[1] - 0.62, P.hearth[2]], 1.25, 0.92, 0.02, 0.05, -1, o.fire * 1.15);
      gl.enable(gl.DEPTH_TEST);
      gl.depthMask(true); gl.disable(gl.BLEND);
      u = pr.clay.u; gl.useProgram(pr.clay.p); bind(0, shadowTex, u.uShadow); gl.uniform1f(u.uTime, o.time); gl.uniform1f(u.uFireAmt, o.fire); bind(1, blank, u.uPieA); bind(2, blank, u.uPieB); things(pr.clay, list, false);
      if (o.bits.length) {
        const n = o.bits.length; if (bitData.length < n * 11) bitData = new Float32Array(n * 22);
        o.bits.forEach((b, i) => { const k = i * 11; bitData[k] = b.x; bitData[k + 1] = b.v; bitData[k + 2] = b.d; bitData[k + 3] = b.size; bitData[k + 4] = b.turn || 0; bitData[k + 5] = b.kind; bitData[k + 7] = b.r; bitData[k + 8] = b.g; bitData[k + 9] = b.b; bitData[k + 10] = b.a; });
        gl.useProgram(pr.bit.p); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false); gl.bindVertexArray(bitVao); gl.bindBuffer(gl.ARRAY_BUFFER, bitBuf); gl.bufferData(gl.ARRAY_BUFFER, bitData, gl.DYNAMIC_DRAW); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, n); gl.depthMask(true);
      }
      /* smooth the edges, let the bright things glow, then develop it like film */
      gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST);
      gl.bindFramebuffer(gl.READ_FRAMEBUFFER, scene.f); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, plain.f); gl.blitFramebuffer(0, 0, W, H, 0, 0, W, H, gl.COLOR_BUFFER_BIT, gl.NEAREST);
      gl.bindVertexArray(empty); u = pr.down.u; gl.useProgram(pr.down.p); let from = plain;
      chain.forEach((c, i) => { gl.bindFramebuffer(gl.FRAMEBUFFER, c.f); gl.viewport(0, 0, c.w, c.h); bind(0, from.t, u.uT); gl.uniform2f(u.uPx, 1 / from.w, 1 / from.h); gl.uniform1f(u.uFirst, i ? 0 : 1); gl.drawArrays(gl.TRIANGLES, 0, 3); from = c; });
      u = pr.up.u; gl.useProgram(pr.up.p); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
      for (let i = chain.length - 1; i > 0; i--) { const a = chain[i], b = chain[i - 1]; gl.bindFramebuffer(gl.FRAMEBUFFER, b.f); gl.viewport(0, 0, b.w, b.h); bind(0, a.t, u.uT); gl.uniform2f(u.uPx, 1 / a.w, 1 / a.h); gl.uniform1f(u.uAmt, 0.72); gl.drawArrays(gl.TRIANGLES, 0, 3); }
      gl.disable(gl.BLEND); u = pr.look.u; gl.useProgram(pr.look.p); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, H); bind(0, plain.t, u.uT); bind(1, chain[0].t, u.uB); gl.uniform1f(u.uTime, o.time); gl.drawArrays(gl.TRIANGLES, 0, 3);
      return true;
    }
    return { gl, frame, resize, unpack, grid, texture, drop: (t) => t && gl.deleteTexture(t), loading, get ready() { return ready; } };
  }

  return {
    make, M,
    /* softness, roughness, shine, how dented */
    mats: { clay: [0.3, 0.75, 0.10, 0.045], dough: [0.55, 0.8, 0.10, 0.05], cloth: [0.35, 0.95, 0.03, 0.05], glaze: [0.25, 0.25, 0.45, 0.03], metal: [0.1, 0.25, 0.9, 0.03], eye: [0.1, 0.05, 1.3, 0], wood: [0.2, 0.7, 0.12, 0.04], pie: [0.35, 0.6, 0.14, 0.03], fur: [0.5, 0.95, 0.04, 0.04] },
    /* where a point in the room lands: across, up, and how far away */
    place: (x, y, z) => [x, y * V.sin + z * V.cos, L.dist + y * V.cos - (z - V.vmid / V.cos) * V.sin],
  };
})();
