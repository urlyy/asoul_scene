import {
  AdditiveBlending, DataTexture, DoubleSide, LinearFilter, PlaneGeometry,
  Sprite, SpriteMaterial, UnsignedByteType,
} from 'three'
import { Reflector } from 'three/addons/objects/Reflector.js'

// Surface coordinates stay fixed to the rails, including when looking back from the train.
const noise = /* glsl */ `
  float hash(vec2 p) {
    vec3 q = fract(p.xyx * vec3(.1031,.11369,.13787));
    q += dot(q, q.yzx + 19.19);
    return fract((q.x + q.y) * q.z);
  }
  float field(vec2 p) {
    vec2 f = fract(p), i = floor(p);
    f = f * f * (3. - 2. * f);
    return mix(mix(hash(i), hash(i + vec2(1,0)), f.x),
               mix(hash(i + vec2(0,1)), hash(i + vec2(1,1)), f.x), f.y);
  }
`

const shader = {
  name: 'StationTide',
  uniforms: { ...Reflector.ReflectorShader.uniforms, tideTime: { value: 0 } },
  vertexShader: /* glsl */ `
    uniform mat4 textureMatrix;
    varying vec4 imagePoint;
    varying vec3 point;
    #include <common>
    #include <logdepthbuf_pars_vertex>
    void main() {
      point = (modelMatrix * vec4(position, 1.)).xyz;
      imagePoint = textureMatrix * vec4(position, 1.);
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.);
      #include <logdepthbuf_vertex>
    }`,
  fragmentShader: /* glsl */ `
    uniform sampler2D tDiffuse;
    uniform float tideTime;
    varying vec4 imagePoint;
    varying vec3 point;
    #include <logdepthbuf_pars_fragment>
    ${noise}
    void main() {
      #include <logdepthbuf_fragment>
      vec2 p = vec2(point.x,-point.z);
      float a = abs(normalize(cameraPosition - point).y);
      float footprint = length(fwidth(p));
      float fine = 1. - smoothstep(.023,.16,footprint);
      float mid = 1. - smoothstep(.10,.59,footprint);
      vec2 scroll = vec2(.24,.37)*tideTime;
      float swell = field(p*vec2(.84,1.36) + .36*scroll)-.5;
      float ripple = field(p*vec2(2.71,5.86) - scroll + swell)-.5;
      float tiny = field(p*vec2(6.9,18.6) + scroll*1.33 + ripple)-.5;
      float crest = swell*.43 + mid*ripple + fine*tiny*.61;
      float across = field(p*vec2(1.37,3.76)+scroll.yx)-.5;
      vec2 uv = imagePoint.xy / imagePoint.w;
      float border = min(min(uv.x,uv.y),min(1.-uv.x,1.-uv.y));
      uv += vec2(.006*across+.004*crest, .035*crest)*smoothstep(0.,.063,border);
      vec3 reflected = texture2D(tDiffuse, clamp(uv,.001,.999)).rgb;
      vec3 deep = mix(vec3(.043,.165,.323), vec3(.008,.073,.207), smoothstep(.012,.24,a));
      float shore = min(abs(p.y-14.54),abs(p.y-23.32));
      float edge = exp(-pow(max(0.,shore+.18*crest)*.306,1.87))
                   * (1.-smoothstep(31.,78.,abs(p.x)));
      // Local pools under the lamps and the shelter shadow, in track coordinates.
      vec2 lamp = (p.x - vec2(-6.68,2.54)) / vec2(2.45,2.87);
      float light = .045+.955*dot(exp(-lamp*lamp),vec2(1.));
      float grazing = 1.-smoothstep(.105,.21,a);
      float pool = light + .13*grazing*exp(-.36*(p.x+4.)*(p.x+4.));
      vec3 shallows = mix(vec3(.058,.378,.517),vec3(.228,1.10,1.113),pool);
      shallows *= 1.-.23*(1.-grazing)*(1.-light);
      shallows += vec3(.012,.054,.067)*grazing;
      shallows += vec3(.023,.056,.076)*mix(crest,swell,edge);
      vec3 color = mix(deep,shallows,edge);
      float spec = smoothstep(.22,.82,crest+.11*across);
      color += vec3(.024,.068,.084)*crest + vec3(.19,.23,.27)*spec*(.23+.36*edge);
      float blend = (.31-.22*smoothstep(.033,.252,a))*(1.-edge*.66);
      if (cameraPosition.y < 0.) blend=0.;
      color = mix(color,reflected*vec3(.92,.96,1.),blend);
      float track = min(abs(p.y-15.76),abs(p.y-23.34));
      float tie = floor(p.x/.695+.5);
      float center = tie*.695;
      if (tie == 4. && p.y < 19.) center -= .016;
      float offset = abs(p.x-center);
      float contact = length(max(vec2(offset-.125,track-1.335),vec2(0.)));
      if (tie >= -122. && tie <= 91.) color *= 1. - .26*exp(-contact*48.)*mid;
      color = mix(vec3(.278,.553,.882),color,smoothstep(.0005,.019,a));
      gl_FragColor = vec4(max(vec3(.001), color),1.);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`,
}

function clouds(material) {
  material.customProgramCacheKey = () => 'station-sky'
  material.onBeforeCompile = program => {
    program.vertexShader = 'varying vec3 ray;\n' + program.vertexShader.replace(
      '#include <begin_vertex>', '#include <begin_vertex>\nray = position;')
    program.fragmentShader = noise + 'varying vec3 ray;\n' + program.fragmentShader.replace(
      '#include <opaque_fragment>', /* glsl */ `
        vec3 d = normalize(ray);
        vec2 p = d.xz * 1.4/max(.04,d.y);
        float value = field(p)*.53 + field(p*2.37)*.25 + field(p*5.2)*.14 + field(p*13.)*.08;
        float haze = smoothstep(.49,.71,value)*smoothstep(.025,.14,d.y);
        outgoingLight *= mix(vec3(.93,.95,.99), vec3(.89,.98,1.17), smoothstep(.065,.25,d.y));
        outgoingLight = mix(outgoingLight,vec3(.25,.46,.82),.05*haze);
        #include <opaque_fragment>`)
  }
}

// These surfaces use separate UV islands and baked diffuse values in both exports.
// Add view-dependent sheen and the local canopy shadow only to the matching material.
const finishes = {
  RailSteel: /* glsl */ `
    // The foot catches the water colour. A very thin sheen follows the crown.
    float wear = field(vec2(p.x*2.7,p.z*49.))-.5;
    float crown = smoothstep(.254,.265,p.z);
    col *= 1.+.029*wear;
    col += vec3(.015,.017,.021)*crown*pow(1.-incidence,3.);
  `,
  Sleeper: /* glsl */ `
    vec2 grain = p.xy + p.z*vec2(.38,.84);
    float fine = 1.-smoothstep(.009,.044,length(fwidth(grain)));
    float fleck = (field(grain*67.)-.5)*fine;
    col *= .985+.03*field(grain*9.)+.09*fleck;
    col *= .9+.1*smoothstep(.0,.027,p.z);
  `,
  CabSill: /* glsl */ `
    // Keep the polished upper return separate from the painted front face.
    float across = abs(p.y-23.34);
    float front = 1.-smoothstep(.56,1.04,across);
    float cap = smoothstep(3.492,3.515,p.z);
    float light = pow(max(0.,dot(v,normalize(vec3(.46,-.09,.884)))),6.);
    float pearl = smoothstep(.17,.45,col.r);
    float exposure = pow(clamp((p.y-22.52)/1.17,0.,1.),1.27);
    col *= mix(vec3(.68,.72,.81),vec3(.87,1.,1.05),front);
    col += vec3(.011,.014,.019)*front*(1.-cap);
    vec3 highlight = vec3(.218,.273,.365) + vec3(.87,.784,.697)*exposure*(.24+.76*light);
    col = mix(col,highlight,cap*pearl*smoothstep(.02,.31,front));
  `,
  CabFrame: /* glsl */ `
    float bead = 1.-smoothstep(3.634,3.717,p.z);
    float turn = smoothstep(-.84,.13,p.y-23.34);
    float gleam = pow(max(0.,dot(v,normalize(vec3(.50,-.10,.86)))),6.);
    col *= vec3(.59,.69,.82) * (.77+.28*turn);
    col += vec3(.29,.193,.104)*gleam*turn*(.28+.72*bead);
    col += vec3(.124,.108,.09)*bead*gleam;
  `,
  RailPaint: /* glsl */ `
    float nose = smoothstep(-9.18,-7.68,p.x);
    float sky = smoothstep(1.88,4.49,p.z);
    float sheen = pow(max(dot(reflected,normalize(vec3(-.03,.17,-1.))),0.),18.);
    float wear = field(vec2(p.x+.57*p.y,p.z)*4.6);
    float awning = smoothstep(2.82,3.64,p.z)*(1.-smoothstep(4.02,4.8,p.z));
    col *= (.79-.18*sky+.07*wear) * vec3(.78,.89,.99);
    col *= 1.-.19*awning;
    col += vec3(.004,.009,.019)*sky;
    col += vec3(.24,.17,.094)*nose*sheen*(.15+.85*sky);
    float rounding = smoothstep(.46,1.33,p.y-23.34)*smoothstep(-8.57,-8.12,p.x);
    col += vec3(.065,.046,.032)*smoothstep(-8.15,-7.88,p.x)*sky;
    col += vec3(.455,.333,.208)*rounding*sky;
    col += vec3(.44,.335,.22)*smoothstep(-7.991,-7.884,p.x)
           * exp(-abs(p.y-23.34)*13.)*smoothstep(3.54,3.63,p.z);
    col += vec3(.63,.52,.39)*rounding*smoothstep(3.5,3.8,p.z);
    col += vec3(.022,.03,.048)*pow(1.-incidence,3.);
    // The access sheet carries a cool sky reflection. The narrow cast
    // shadow under the rail fades into the rolled waist panel below it.
    float vent = smoothstep(-13.19,-13.07,p.x)*(1.-smoothstep(-10.32,-10.27,p.x));
    float apron = smoothstep(2.826,2.987,p.z)*(1.-smoothstep(3.31,3.424,p.z));
    float underRail = exp(-abs(p.z-2.741)*17.)*(1.-smoothstep(2.735,2.744,p.z));
    float enamel = smoothstep(2.07,2.39,p.z)*(1.-smoothstep(2.68,2.79,p.z));
    float crease = exp(-abs(p.z-3.157)*83.);
    float lip = exp(-abs(p.z-4.346)*19.);
    vec3 press = mix(vec3(.606,.652,.708),vec3(.775,.84,.905),smoothstep(2.913,3.39,p.z));
    col *= mix(vec3(1.),press,vent*apron);
    col *= 1.-vent*(.71*underRail+.06*crease+.24*lip+.07*enamel);
    col += vent*(vec3(.001,.005,.011)*enamel + vec3(0.,.014,.023)*apron);
    col += vent*vec3(.009,.033,.057)*smoothstep(4.136,4.172,p.z)*(1.-smoothstep(4.346,4.38,p.z));
    float sillShade = smoothstep(-10.28,-9.6,p.x)*(1.-smoothstep(-8.53,-8.19,p.x));
    float belt = smoothstep(2.72,2.95,p.z)*(1.-smoothstep(3.38,3.55,p.z));
    col *= 1.-sillShade*(.14*smoothstep(3.,3.3,p.z)+.24*belt);
  `,
  CoolingBank: /* glsl */ `
    // Louver faces receive less sky near the hood and under the top
    // reveal. The glints follow the rolled edges as the camera moves.
    float z = p.z;
    vec2 uv = vec2(p.x*1.3,z*3.);
    float metal = field(uv*3.) + .28*(field(uv*13.)-.5);
    float recess = abs(p.y-23.34);
    float face = smoothstep(1.602,1.63,recess);
    float rake = clamp(.69+.36*n.y,.35,1.05);
    float spec = pow(max(dot(reflected,normalize(vec3(-.52,.29,.8))),0.),12.);
    if (z > 4.3) {
      float occlusion = smoothstep(4.52,4.924,z);
      float glint = exp(-abs(z-4.436)*16.);
      col *= (1.-.557*occlusion)*(.83+.19*rake)*(.89+.129*metal);
      col += vec3(.003,.004,.008)*glint;
      col += vec3(.008,.011,.018)*spec;
      col = col*.73+mix(vec3(.017,.042,.085),vec3(.003,.014,.051),occlusion);
    } else if (z > 3.32) {
      float canopy = smoothstep(3.91,4.133,z)*(1.-smoothstep(4.126,4.15,z));
      float rim = 1.-smoothstep(.034,.159,abs(z-3.405));
      float light = .824+.171*face+.038*rake-.34*canopy-.062*rim;
      col *= light*(.92+.084*metal);
      col += vec3(.002,.004,.006)*spec;
      col = col*.56 + mix(vec3(.05,.085,.107),vec3(.028,.054,.083),canopy);
    } else {
      col *= (.94+.1*metal)*(.923+.086*n.y);
      col += vec3(.004,.007,.009)*max(n.y,0.);
      col += vec3(.002,.009,.014)*smoothstep(3.11,3.16,z);
    }
  `,
  Pilot: /* glsl */ `
    // Recessed face below the headlamps, with painted steel on the cheek,
    // exposed edges at the draw head and a separate rubber hose.
    float depth = abs(p.y-23.34);
    float shadow = smoothstep(1.487,1.681,p.z)*(1.-smoothstep(1.706,1.785,p.z));
    float well = 1.-smoothstep(.04,.306,p.x+7.812);
    float dry = field(vec2(p.x+.43*p.y,p.z-.54*p.y)*13.);
    float sheen = pow(max(dot(reflected,normalize(vec3(.51,.41,.73))),0.),17.);
    float plane = clamp(.80+.23*n.y+.061*abs(n.z),.46,1.18);
    col *= vec3(.91,.963,.995)*plane*(.866+.2*dry);
    col *= 1.-.668*shadow*well;
    col += vec3(.013,.016,.024)*sheen;
    col += vec3(.005,.008,.012)*pow(1.-incidence,3.);
    col *= 1.-.205*(1.-smoothstep(.241,.801,depth))*well;
    float lens = smoothstep(-7.512,-7.485,p.x)*smoothstep(1.8,1.879,p.z);
    float gleam = exp(-abs(p.z-2.04)*17.);
    col *= 1.-.41*lens*(1.-gleam);
    col += vec3(.065,.055,.043)*gleam*lens;
    float beam = smoothstep(.706,.765,p.z)*(1.-smoothstep(.811,.845,p.z));
    col += vec3(.036,.017,.014)*beam*well;
  `,
  RailGlass: /* glsl */ `
    // Each pane reflects the horizon along its own rake. The warm light
    // also picks up the return at the outer corner of the cab.
    float nose = smoothstep(-8.51,-8.17,p.x);
    float dy = (p.y-23.34)/1.56;
    vec3 pane = normalize(vec3(1.,.204,-sign(dy)*.112));
    vec3 ray = reflect(-v,pane);
    float sun = pow(max(dot(ray,normalize(vec3(.095,.21,-1.))),0.),49.);
    float rim = pow(max(dot(ray,normalize(vec3(-.095,.147,-1.))),0.),81.);
    float horizon = 1.-smoothstep(.04,.4,abs(reflected.y));
    col *= vec3(.62,.72,.82)*(.87+.17*horizon);
    col += vec3(.018,.038,.067)*horizon;
    float glint = smoothstep(.1,.47,dy)*(.49+.51*rim);
    float bead = exp(-abs(p.z-3.64)*14.);
    col += nose*(vec3(.038,.032,.025) + vec3(.166,.131,.089)*sun + vec3(.91,.825,.72)*glint);
    col += vec3(.067,.089,.12)*pow(1.-incidence,3.);
    col *= 1.-.28*nose*exp(-abs(dy+.46)*9.);
    col += vec3(.18,.13,.088)*bead*nose*smoothstep(-.46,-.019,dy);
      col *= 1.-.11*smoothstep(-10.38,-10.08,p.x)*(1.-smoothstep(-8.56,-8.37,p.x));
  `,
  TruckFrame: /* glsl */ `
    float depth = abs(p.y-23.34);
    float exposure = smoothstep(.76,1.53,depth);
    vec2 uv = vec2(p.x-.61*p.y,p.z+.32*p.y);
    float wear = field(uv*7.)+.26*field(uv*19.);
    float edge = pow(max(dot(reflected,normalize(vec3(.24,.84,.41))),0.),11.);
    float lit = smoothstep(.025,.125,col.g);
    float rim = pow(1.-incidence,3.);
    // Cylinders, spring wire and recessed wheel faces have different
    // exposure to the sky. Narrow highlights follow the curved steel.
    float barrel = smoothstep(1.43,1.55,depth)*smoothstep(1.23,1.36,p.z);
    float band = exp(-abs(n.y-.45)*6.8)*smoothstep(.37,.83,abs(n.z));
    float wire = (1.-smoothstep(1.14,1.29,p.z))*smoothstep(1.03,1.22,depth);
    float underLip = 1.-.34*exp(-abs(p.z-1.276)*21.);
    float recess = smoothstep(1.06,1.41,depth);
    float seat = 1.-.36*exp(-abs(p.z-1.12)*18.)*(1.-recess);
    float gleam = pow(max(0.,dot(reflected,normalize(vec3(-.16,.58,.81)))),14.);
    col *= vec3(.64,.80,1.)*(.28+.62*exposure+.24*wear)*underLip;
    col *= (.82+.19*smoothstep(.4,1.35,p.z))*seat;
    col *= .80+.20*recess+.085*(field(uv*3.8)-.5);
    col *= 1.+.48*barrel*n.y;
    col += vec3(.072,.095,.142)*edge*(.22+.78*exposure)*(.34+.66*lit);
    col += vec3(.087,.116,.17)*band*(barrel+.69*wire);
    col += vec3(.068,.079,.096)*gleam*wire;
    col += vec3(.007,.01,.013)*rim + vec3(.001,.002,.003);
  `,
  Bogie: /* glsl */ `
    float shadow = 1.-smoothstep(.92,1.52,abs(p.y-23.34));
    float edge = pow(max(dot(reflected,normalize(vec3(.41,.84,.35))),0.),14.);
    col *= vec3(.66,.79,1.)*(.84+.33*n.y-.51*shadow);
    col += vec3(.002,.005,.009)*(1.-smoothstep(.48,1.61,p.z));
    col += vec3(.101,.13,.17)*edge*(1.-.75*shadow);
    if (p.x < -8.91 && p.z < 2.02) {
      float body = smoothstep(1.58,1.79,p.z);
      float cylinder = smoothstep(1.29,1.45,abs(p.y-23.34))*body;
      col *= (1.-.57*body*shadow)*(.94+.19*n.y);
      col += vec3(.067,.091,.14)*cylinder*exp(-abs(n.y-.51)*7.);
      col += vec3(.012,.015,.014)*(1.-smoothstep(.86,1.17,p.z));
    }
    float apron = smoothstep(-8.57,-8.06,p.x);
    col *= mix(vec3(1.),vec3(1.52,1.36,1.11),apron);
    col += vec3(.008,.014,.012)*apron;
      if (p.z > 3.6) col *= vec3(.32,.43,.6);
  `,
  BellMetal: /* glsl */ `
    float edge = pow(max(dot(reflected,normalize(vec3(-.68,.72,.06))),0.),18.);
    float wear = field(vec2(p.x+p.y*.63,p.z-p.y*.71)*16.);
    col *= vec3(.88,.94,1.)*(.89+.13*wear);
    col += vec3(.42,.305,.228)*edge;
    col += vec3(.063,.079,.11)*pow(1.-incidence,4.);
  `,
  Enamel: /* glsl */ `
    float rim = exp(-abs(p.z-2.467)*126.);
    float sky = pow(clamp(dot(reflected,normalize(vec3(.49,.16,1.))),0.,1.),9.);
    float enamel = smoothstep(.028,.18,col.g);
    col += vec3(.023,.022,.019)*sky*enamel + vec3(.43,.44,.45)*rim;
    col += vec3(.046,.062,.082)*pow(1.-incidence,3.);
  `,
  Cedar: /* glsl */ `
    float x = min(abs(p.x+4.79),abs(p.x+2.54));
    float ends = smoothstep(.77,.97,x);
    float shadow = 1.-smoothstep(1.175,1.25,p.z);
    float facing = max(n.y,0.);
    float upper = max(n.z,0.);
    col *= (.77 + .21*upper + .20*facing + .08*n.y) * (1.-.14*ends);
    col *= 1.-.23*shadow;
    col *= vec3(1.04,.987,.936);
    float gloss = max(dot(reflected,normalize(vec3(.13,.94,.29))),0.);
    col += vec3(.056,.046,.032)*pow(gloss,14.)*(1.-.76*ends);
    col += vec3(.019,.023,.031)*pow(1.-incidence,3.)*upper;
  `,
  AwningTray: /* glsl */ `
    float roll = smoothstep(18.69,18.99,p.y);
    vec3 face = mix(vec3(.159,.15,.145),vec3(.081,.09,.102),roll);
    face += vec3(.042,.046,.049)*smoothstep(18.95,19.,p.y)*(1.-smoothstep(19.02,19.08,p.y));
    face *= 1.-.45*smoothstep(19.1,20.54,p.y);
    col = face*(.90+.11*field(vec2(p.x*3.,p.y*9.)));
  `,
  AwningTrim: /* glsl */ `
    float nearEnd = 1.-smoothstep(-7.44,-4.33,p.x);
    float east = smoothstep(-3.66,-1.01,p.x);
    float tarnish = field(vec2(p.x*6.8,p.y*16.8));
    float wear = smoothstep(.66,.95,tarnish);
    col = mix(col,vec3(.159,.152,.165),.59)*(.66+.64*nearEnd+.31*east);
    col *= 1.-.32*wear;
    col += vec3(.034,.026,.024)*nearEnd;
    col += vec3(.022,.021,.019)*(1.-abs(n.y));
  `,
  AwningSteel: /* glsl */ `
    vec2 st = vec2(p.x+.21*p.y,p.z-.84*p.y);
    float scale = 1.-smoothstep(.009,.052,length(fwidth(st)));
    float fleck = field(st*6.) + scale*.49*(field(st*26.)-.5);
    float rear = smoothstep(18.37,19.55,p.y);
    float west = 1.-smoothstep(-7.98,-2.36,p.x);
    float eave = 1.-smoothstep(16.916,17.01,p.y);
    float high = smoothstep(3.47,3.87,p.z);
    float shade = 1.-.29*smoothstep(.67,.96,fleck);
    float cover = smoothstep(18.57,19.17,p.y)*smoothstep(3.5,3.55,p.z);
    col *= vec3(.80,.86,.96)*(.87-.32*rear)*shade;
    col += vec3(.024,.022,.019)*high*(1.-rear)*west;
    col += vec3(.009,.022,.042)*rear;
    col += vec3(.007,.008,.012)*pow(1.-incidence,3.);
    float upright = 1.-smoothstep(3.13,3.4,p.z);
    col = mix(col,vec3(.111,.112,.13)*(.83+.15*shade),.33*upright);
    col += vec3(.023,.019,.018)*(1.-high)*(1.-rear)*smoothstep(2.98,3.24,p.z);
    col = mix(col,vec3(.031,.049,.08)*(.68+.32*shade),.91*cover);
    col += vec3(.006,.002,.001)*upright;
    col += vec3(.019,.018,.024)*west*(1.-rear)*high;
    // Bounce from the platform reaches the soffit of the outer arm.
    float bend = smoothstep(3.,3.18,p.z)*(1.-smoothstep(3.37,3.56,p.z));
    float soffit = 1.-smoothstep(-.55,.08,n.y);
    col += vec3(.021,.019,.016)*soffit*bend*(1.-rear);
    col *= 1.-.16*bend*rear;
    vec3 edge = mix(vec3(.027,.042,.073),vec3(.265,.402,.511),west);
    col = mix(col,edge*(.94+.06*shade),eave*smoothstep(4.042,4.075,p.z));
    col += vec3(.034,.033,.029)*west*eave;
  `,
  CastSteel: /* glsl */ `
    // Separate broad oxidation from fine flaking so old paint doesn't sparkle in motion.
    vec2 uv = vec2(p.x+.64*p.y,p.z-.36*p.y);
    float pixel = length(fwidth(uv));
    float mid = 1.-smoothstep(.012,.055,pixel);
    float fine = 1.-smoothstep(.003,.018,pixel);
    float m = field(uv*16.) + mid*.57*(field(uv*47.)-.5) + fine*.42*(field(uv*122.)-.5);
    float oldPaint = smoothstep(.738,.98,m);
    float yellowPaint = smoothstep(.09,.24,col.r-2.*col.b);
    float scar = oldPaint*(.16+.62*yellowPaint);
    float light = max(n.y,0.);
    float gloss = pow(max(dot(reflected,normalize(vec3(.59,.78,.19))),0.),22.);
    float sheen = pow(max(dot(reflected,normalize(vec3(-.73,.43,-.54))),0.),24.);
    float foot = smoothstep(0.,.67,p.z);
    col *= vec3(.84,.89,.97)*(.78+.39*light+.22*n.y);
    col *= 1.-scar;
    col += vec3(.079,.075,.068)*(gloss+.49*sheen)*(1.-oldPaint*.54);
    col += vec3(.005,.036,.049)*(1.-foot);
    col += vec3(.031,.044,.058)*pow(1.-incidence,3.);
  `,
  Zinc: /* glsl */ `
    col += vec3(.019,.017,.016)*pow(max(dot(reflected,normalize(vec3(.67,.21,.75))),0.),7.);
    col *= .85+.15*smoothstep(.78,.94,p.z);
  `,
  Bollard: /* glsl */ `
    col *= .56+.43*max(n.z,0.)+.14*n.x;
    col += vec3(.003,.031,.04)*(1.-smoothstep(0.,.21,p.z));
  `,
}

function stationFinish(material) {
  const finish = finishes[material.name]
  material.customProgramCacheKey = () => 'zhijiang-' + material.name
  material.onBeforeCompile = program => {
    const header = 'varying vec3 finishPoint;\n'
    program.vertexShader = header + program.vertexShader.replace(
      '#include <begin_vertex>', '#include <begin_vertex>\nfinishPoint = (modelMatrix * vec4(position,1.)).xyz;')
    program.fragmentShader = noise + header + program.fragmentShader.replace(
      '#include <opaque_fragment>', /* glsl */ `
        vec3 p = vec3(finishPoint.x,-finishPoint.z,finishPoint.y);
        vec3 col = outgoingLight;
        vec3 v = normalize(cameraPosition-finishPoint);
        vec3 normalArea = cross(dFdx(finishPoint),dFdy(finishPoint));
        vec3 n = normalArea * inversesqrt(max(dot(normalArea,normalArea),1.e-24));
        float incidence = clamp(dot(n,v),0.,1.);
        vec3 reflected = reflect(-v,n);
        ${finish}
        float fog = smoothstep(17.,82.,distance(cameraPosition,finishPoint));
        ${['RailSteel', 'Sleeper'].includes(material.name)
          ? 'fog *= mix(.25,1.,smoothstep(28.,54.,distance(cameraPosition,finishPoint)));' : ''}
        ${['Bogie', 'TruckFrame'].includes(material.name)
          ? 'fog *= mix(.26,1.,smoothstep(1.16,1.84,abs(p.y-23.34)));' : ''}
        outgoingLight = mix(col,vec3(.284,.552,.87),.43*fog);
        #include <opaque_fragment>`)
  }
}

function stationLight(material) {
  material.customProgramCacheKey = () => 'station-fill'
  material.onBeforeCompile = program => {
    const declaration = 'centroid varying vec3 stationPoint;\n'
    program.vertexShader = declaration + program.vertexShader.replace(
      '#include <begin_vertex>', '#include <begin_vertex>\nstationPoint = position;')
    program.fragmentShader = noise + declaration + program.fragmentShader.replace(
      '#include <opaque_fragment>', /* glsl */ `
        vec3 p = vec3(stationPoint.x,-stationPoint.z,stationPoint.y);
        vec3 col = outgoingLight;
        float grain = field(p.xy*17. + p.z*vec2(12.,21.));
        float wear = field(p.xy*6. + p.z*vec2(3.,9.));
        col *= .956 + .055*grain + .047*wear;
        // Keep reflected fill on the crossing clear of the platform wall.
        // The wall lies exactly 1.36 m off centre, so a hard cutoff there
        // would toggle with rounding of the interpolated world position.
        float track = min(abs(p.y-15.76),abs(p.y-23.34));
        float fill = (1.-smoothstep(1.22,1.34,track)) * smoothstep(.0,.04,p.z)
                   * (1.-smoothstep(.26,.30,p.z));
        if (fill > 0.) {
          float rim = smoothstep(.19,.27,p.z);
          vec3 bounce = col*(.69 + .27*rim);
          bounce += vec3(.027,.046,.065)*smoothstep(.81,1.31,track);
          bounce += vec3(.13,.126,.122)*rim;
          col = mix(col,bounce,fill);
        }
        if (p.y > 21.41 && p.y < 25. && p.x < -6.75 && p.z > .265) {
          float sky = smoothstep(1.68,4.36,p.z);
          float light = exp(-.46*abs(p.x+7.4));
          col *= vec3(.65,.74,.86) * (.64+.38*sky);
          col += vec3(.099,.092,.078)*light*sky;
          col += vec3(.013,.028,.049)*sky;
          col *= .71+.29*smoothstep(.24,.88,p.z);
        }
        if (p.y > 17.07 && p.y < 21.27 && p.x < 4.37 && p.x > -10.9) {
          float pool = exp(-.125*pow(abs(p.x+5.34),2.)-.15*pow(abs(p.y-18.96),2.));
          if (p.z < .76) {
            col *= (.68+.25*smoothstep(.22,.76,p.z))*(.81+.27*pool);
            col += vec3(.057,.044,.023)*smoothstep(.58,.76,p.z);
          } else if (p.z < 3.12) {
            col *= vec3(.75,.79,.94) + pool*vec3(.25,.21,.16);
            col *= .76+.24*smoothstep(.76,1.22,p.z);
            col += vec3(.015,.013,.011)*pool;
          } else {
            float wash = exp(-abs(p.z-3.78)*8.)*smoothstep(.1,.8,3.75-abs(p.x+4.28));
            col += vec3(.17,.151,.13)*wash;
          }
        }
        // Cooler marine haze, held off near the viewer to keep small print legible.
        float fog = smoothstep(15.,82.,distance(cameraPosition,stationPoint));
        outgoingLight = mix(col*vec3(.94,.96,1.),vec3(.284,.552,.87),.43*fog);
        #include <opaque_fragment>`)
  }
}

// White lamp diffusion only, with one depth-tested halo fixed to each physical luminaire.
function lampHalos(model) {
  const n = 96
  const pixels = new Uint8Array(n*n*4).fill(255)
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    const r = Math.hypot(x+.5-n/2, y+.5-n/2) * 2/n
    pixels[4*(y*n+x)+3] = 255 * Math.max(0, 1-r)**3 * Math.exp(-2*r)
  }
  const map = new DataTexture(pixels, n, n)
  map.magFilter = map.minFilter = LinearFilter
  map.needsUpdate = true
  const material = new SpriteMaterial({
    map, color: 0xffeed9, blending: AdditiveBlending, depthWrite: false, opacity: .98,
  })
  const amber = material.clone()
  amber.color.setHex(0xffb532)
  const lamps = []
  model.scene.traverse(node => {
    if (node.material?.name !== 'Opal') return
    const bounds = node.geometry.boundingBox
    if (bounds.min.y < 5) return
    const marker = bounds.min.y < 6
    const halo = new Sprite(marker ? amber : material)
    bounds.getCenter(halo.position)
    if (marker) halo.position.z = bounds.max.z + .012
    else halo.position.y = bounds.min.y - .013
    halo.scale.setScalar(marker ? .56 : 1.14)
    lamps.push(halo)
  })
  model.scene.add(...lamps)
}

export function setupStation(model, world, renderer) {
  // The static GLB contains a painted sea for use in offline viewers.
  model.scene.traverse(node => {
    if (node.material?.name === 'Tide') node.visible = false
    if (node.material?.name === 'Horizon') clouds(node.material)
    if (node.material?.name === 'Station') stationLight(node.material)
    if (finishes[node.material?.name]) stationFinish(node.material)
  })
  lampHalos(model)
  const water = new Reflector(new PlaneGeometry(1940, 1940), {
    shader, textureWidth: 1152, textureHeight: 648, multisample: 0,
  })
  if (!renderer.extensions.has('EXT_color_buffer_float')) {
    water.getRenderTarget().texture.type = UnsignedByteType
  }
  water.rotation.x = -Math.PI / 2
  water.material.side = DoubleSide
  world.add(water)
  // Only the water moves. Its reflected image can be reused at a stationary pose.
  const reflect = water.onBeforeRender
  let refresh = true
  water.onBeforeRender = function (renderer, scene, camera) {
    if (!refresh || camera.position.y <= 0) return
    reflect.call(this, renderer, scene, camera)
    refresh = false
  }
  let last = performance.now()
  return (camera, dirty) => {
    const now = performance.now()
    if (!dirty && (document.hidden || now - last < 40)) return false
    refresh ||= dirty
    water.material.uniforms.tideTime.value += Math.min(.12, (now - last) / 1000)
    last = now
    return true
  }
}
