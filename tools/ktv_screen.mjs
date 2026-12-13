// Offline texture for the two karaoke consoles in scene 21. The menu, controls
// and inset video are all artwork on a single 16:9 surface.
import { launchBrowser } from './browser.mjs'
import { mkdir, readFile } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'

const output = new URL('../.work/ktv-screen.png', import.meta.url)
// The original 235 px square contains a 205 × 66 px transparent wordmark.
// Use its alpha channel as supplied. Only the light behind the mark is drawn.
const logo = await readFile(new URL('ktv_logo.png',import.meta.url),'base64')
const times = (n, draw) => Array.from({length:n}, (_,i)=>draw(i)).join('')
const stops = colors => colors.split(' ').map((c,i,a) =>
  `<stop offset="${i/(a.length-1)}" stop-color="#${c}"/>`).join('')
const gradient = (id, colors, x=0, y=1) =>
  `<linearGradient id="${id}" x2="${x}" y2="${y}">${stops(colors)}</linearGradient>`
const radial = (id, colors, cx=.35, cy=.26) =>
  `<radialGradient id="${id}" cx="${cx}" cy="${cy}" r=".76">${stops(colors)}</radialGradient>`
const dot = (x,y,r,c) => `<circle cx="${x}" cy="${y}" r="${r}" fill="url(#${c})"/>`
const star = (x,y,size,c='gold') =>
  `<path transform="translate(${x} ${y}) scale(${size/50})"
  d="M0-50 15-17 51-15 22 9 31 45 0 26-31 45-23 9-51-15-15-17Z"
  fill="url(#${c})" stroke="#fff5ae" stroke-width="3" stroke-linejoin="round"/>`
const face = (x,y,t,cls='menu') => `<text class="${cls}" x="${x}" y="${y}">${t}</text>`

const defs = `
  ${gradient('chrome','f9ffff bdcde7 ffffff 6962a4 4f4976 c3c7e8 ffffff',.3)}
  ${gradient('ice','8beaff ffffff b7d7ff 475999 34366c 789dff ebefff',.83,.55)}
  ${gradient('gold','fffcd6 fff837 ffb90e dc6807 ffbc39',.25)}
  ${gradient('pink','fff1fe ff85dd f40991 bd065e 620787',.3)}
  ${gradient('red','fff2d4 f84c46 cb0519 8f0118 ec2d18',.18)}
  ${gradient('glass','fcffffee dffaff88 ffffff00')}
  ${gradient('ocean','142291 154fd4 118ee5 68eeff c3fefe',.12)}
  ${gradient('cyan','dfffff 6ef9fa 24c2e4 0463a9',.4)}
  ${gradient('paper','975430 ffd997 ffffff fff0c4 d49b6a fff8e0',.13)}
  ${gradient('grooves','020320 585578 181632 080716 68647d 090421',.67)}
  ${gradient('case','46225f 140e35 a85c39 301331',.5)}
  ${gradient('book','4e220e 90532f 381b1a',1,.23)}
  ${radial('cd','fffde4 a5f0ff e7c7fe fffffe b2b9e3 6b699e')}
  ${radial('pearl','fffefa fffbf9 ffca47 e77509 965114')}
  <radialGradient id="flare">${stops('ffffff b0f8ffaf 4bf9ff44 1af1ff00')}</radialGradient>
  ${gradient('bar','4aaaff94 5068eacf 5e45d5ef 5469f4ce 8adfff60')}
  ${gradient('cap','f19fff c359ef 9922ca 810bae 51147d 250e49')}
  ${gradient('rim','f3e7ff bab1fa 7058bf 9f7ae2 403084 241354',.56)}
  ${gradient('panel','493478 2c2256 211942 1a1538 2e225e')}
  ${gradient('bezel','241c34 161223 121022 0e0b18 1c1330',.32)}
  ${gradient('polish','c3affc66 5141ad4a 39338300',.07)}
  ${gradient('hair','fffee7 fff383 ffc135 d6731f a8350b',.53)}
  ${radial('skin','ffffea ffdda3 f6ab73 b24c34')}
  ${gradient('fade','7952e300 b449f488 d93bfcff ffffff f77df6 5824bd00',1,0)}
  ${gradient('laser','4dccff00 348dff92 85faff e3ffff 88faff 1668ff00',1,0)}
  ${gradient('screen','080d31 121c54 122677 114095 071532')}
  ${gradient('type','bcffff 64f9ff 49e3fb 83ffff')}
  ${gradient('floor','056cdd 084daa 053588 0b2860')}
  ${gradient('beam','1567ff00 3ec4ff88 7ffaffbf 35befa75')}
  ${gradient('ribbon','c113ff00 d02cf499 f74dff ffdfff b832fc 6e23db00',1,0)}
  ${gradient('progress','170c31 5f2358 180d31 100b26 443563')}
  ${gradient('strip','09061a77 251747 322465 24184f 150e38')}
  ${[2,6,12,18].map(n=>`<filter id="b${n}" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="${n}"/></filter>`).join('')}
  <clipPath id="sphere"><circle r="58"/></clipPath>
  <clipPath id="video"><rect width="738" height="458" rx="4"/></clipPath>
  <mask id="logo" mask-type="alpha" maskUnits="userSpaceOnUse" x="0" y="0" width="205" height="66">
    <image x="-9" y="-80" width="235" height="235" href="data:image/png;base64,${logo}"/>
  </mask>
  <g id="wordmark" mask="url(#logo)"><rect width="205" height="66" fill="url(#type)"/></g>
  <pattern id="mesh" width="7" height="7" patternUnits="userSpaceOnUse">
    <path d="M0 0L7 7M0 7L7 0" stroke="#604319" stroke-width="1.4" opacity=".75"/>
  </pattern>
  <pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse">
    <path d="M0 .5H4" stroke="#0c1241" opacity=".16"/>
  </pattern>
`

// Anchors follow the screen's perspective in the 06:40 and 08:29 shots.
const waves = [
  'M75 916C330 605 752 1085 875 885S1050 620 1190 815S1559 811 1700 622',
  'M36 905C410 563 815 1155 914 813S1234 955 1338 787S1691 392 1919 735',
  'M5 916C364 632 741 1050 912 902S996 626 1191 890S1548 973 1767 556'
]
const background = `
  ${[[113,398,72],[370,416,81],[552,362,92],[576,268,74],[699,454,28],[902,380,30],[1031,400,14],[936,74,30],[989,48,15],[462,183,76],[235,508,13]].map(
    ([x,y,r])=>`<circle cx="${x}" cy="${y}" r="${r}" fill="#6fffff" opacity=".28" filter="url(#b6)"/>`).join('')}
  <path d="M61 887C322 661 617 874 792 933C994 1002 953 799 1128 801L1094 1073C949 1030 866 1076 668 913C457 785 250 738 61 887Z"
    fill="url(#ribbon)" opacity=".82"/>
  ${waves.map((d,i)=>`<g opacity="${[.88,.67,.45][i]}">
    <path d="${d}" stroke="#df1aff" stroke-width="50" fill="none" opacity=".63" filter="url(#b18)"/>
    ${times(24,j=>`<path d="${d}" transform="translate(0 ${j*1.9})" fill="none" stroke="url(#fade)" stroke-width="${j<3?3:1.5}" opacity="${.59-j*.019}"/>`)}
    <path d="${d}" stroke="url(#fade)" stroke-width="7" fill="none" filter="url(#b2)"/>
  </g>`).join('')}
  <rect x="0" y="80" width="1920" height="73" fill="url(#bar)"/>
  <path d="M0 81H1920M0 152H1920" stroke="#a8e9ff" stroke-width="3" opacity=".54"/>
  ${face(20,130,'首页 — 选歌','heading')}
`

function disc() {
  return `${dot(0,0,58,'cd')}
    <g opacity=".75" fill="#fff"><path d="M0 0L-43-36A57 57 0 0 1-12-55Z"/><path d="M0 0L44 36A57 57 0 0 1 12 55Z"/></g>
    <circle r="54" fill="none" stroke="white" stroke-width="2"/>
    <circle r="19" fill="none" stroke="#9189b9" stroke-width="2"/>
    ${dot(0,0,11,'ice')}`
}
function gear(x,y,size) {
  const teeth = times(10,i=>`<rect x="-8" y="-50" width="16" height="21" rx="2" transform="rotate(${i*36})"/>`)
  const body = `${teeth}<circle r="29" fill="none" stroke-width="22" stroke="currentColor"/>`
  return `<g transform="translate(${x} ${y}) scale(${size}) rotate(15) skewX(-8)">
    <g transform="translate(3 6)" fill="#50457e" color="#50457e">${body}</g>
    <g fill="url(#chrome)" color="#eef7ff">${body}</g>
    <circle r="29" fill="none" stroke="url(#ice)" stroke-width="18"/>
    <circle r="19" fill="none" stroke="#494279" stroke-width="3"/>
    <circle r="38" fill="none" stroke="#fff" stroke-width="1.5"/>
  </g>`
}
function letters() {
  return [['Y',-41,-5,-20,'pink'],['S',-29,52,10,'cyan'],['M',20,28,-6,'gold']].map(([t,x,y,a,c])=>
    `<g transform="translate(${x} ${y}) rotate(${a})" text-anchor="middle" font-family="Arial Black,Arial" font-weight="900" font-size="85">
    ${times(9,i=>`<text x="${9-i}" y="${9-i}" fill="${i===8?'url(#'+c+')':'#3a2559'}" stroke="${i===8?'#fff7da':'#301752'}" stroke-width="1.1">${t}</text>`)}
    </g>`).join('')
}

const icons = [
  `<g transform="rotate(-12)">${disc()}
    <path fill="url(#gold)" stroke="#fff1a4" stroke-width="3" d="M3 34V-23L56-34V24C56 42 21 46 21 30Q21 15 44 17V-13L15-7V39C15 59-25 59-25 42Q-24 29 3 34Z"/>
    <g transform="translate(-22 -38) rotate(-9) scale(.78)"><rect x="-31" y="-14" width="62" height="29" rx="10" fill="url(#pink)" stroke="#fff" stroke-width="2"/>
    <text fill="white" font-family="Arial" font-size="22" font-style="italic" font-weight="900" x="-26" y="8">NEW</text></g>
  </g>`,
  `<g transform="skewY(-6)">
    <path d="M-47-45L50-60 40 53-31 39Z" fill="#8b1928" stroke="#ffc9c4" stroke-width="3"/>
    <path d="M-45-44L40-51 28 56-47 33Z" fill="url(#red)" stroke="#ff9f77" stroke-width="2"/>
    <path d="M-44-40L37-48 33-22Q4-4-45 1Z" fill="url(#glass)"/>
    <path d="M-45 24Q10 19 31-31Q14-8-45-4Z" fill="url(#paper)"/>
    ${star(-46,6,24)}<path d="M-3-40L22-43" stroke="white" stroke-width="3" stroke-linecap="round"/>
  </g>`,
  `<g transform="rotate(-18)">
    <ellipse rx="78" ry="19" fill="none" stroke="url(#chrome)" stroke-width="6"/>
    ${dot(0,0,58,'ocean')}
    <g clip-path="url(#sphere)">
      <g stroke="#c8fbff" stroke-width="1.2" fill="none" opacity=".65">
        <ellipse rx="27" ry="58"/><ellipse rx="49" ry="58"/>
        ${times(6,i=>`<path d="M-59 ${i*18-51}q59 10 118 0"/>`)}
      </g>
      <path fill="#eefaff" d="M-57-29L-34-44-17-42-11-35-20-26-17-18-29-16-33-3-22 2-21 9-38 1-45-18ZM-22 6L-6 10 1 21-15 44-21 37-19 30-28 17ZM-5-40L5-49 31-41 50-28 42-14 34-21 29-7 17 2 9-13-2-12 1-20 8-23ZM5-6L23-4 25 8 10 28 3 18 1 7-6 4ZM25 31L39 21 49 31 35 37Z"/>
      <ellipse cx="-14" cy="-39" rx="48" ry="26" fill="url(#glass)"/>
    </g>
    <path d="M-78 0C-78 26 78 26 78 0" stroke="url(#paper)" stroke-width="7" fill="none"/>
    ${star(54,-17,10)}
  </g>`,
  `<g transform="translate(5 -6)">
    <path d="M-24 19Q-25 3-27-23C-29-68 28-74 36-40Q43-30 43 24Z" fill="url(#hair)"/>
    <path d="M-7-9L-8 9C-37 14-40 29-38 51H45C47 17 36 16 17 7L15-9Z" fill="url(#skin)"/>
    <ellipse cx="3" cy="-23" rx="28" ry="31" fill="url(#skin)"/>
    <path d="M-24-12C-34-25-26-62 5-61Q39-62 35-13Q22-22 11-45Q-4-24-23-28Z" fill="url(#hair)"/>
    <path d="M-21-42Q-3-67 22-52" fill="none" stroke="#fffcc2" stroke-linecap="round" stroke-width="4"/>
    <path d="M-36 33Q-16 16 4 34Q23 18 46 32V57Q43 65 4 65Q-37 65-36 57Z" fill="url(#red)"/>
    <circle cx="31" cy="-10" r="5" fill="url(#pearl)"/>
    <g transform="translate(-30 -1)">
      <path d="M-14 17V63M-30 63H2" stroke="url(#ice)" stroke-width="7"/>
      <g transform="rotate(-32)">
        <path d="M-41-4L0-9V9L-41 4Z" fill="url(#ice)" stroke="#251b46" stroke-width="2"/>
        ${dot(6,0,15,'chrome')}<circle cx="6" r="14" fill="url(#mesh)" opacity=".68"/>
        <path d="M-1-12V12" stroke="#eee" stroke-width="4"/>
      </g>
    </g>
  </g>`,
  letters(),
  `<path d="M-43-46H46Q30-34 29 1Q27 39 46 48H-43Q-58 23-46-9L-59-12Q-67-44-43-46Z" fill="url(#paper)" stroke="#d5b37c" stroke-width="2"/>
   <path d="M-58-12Q-55-18-45-11L-39-35Q-53-39-58-12" fill="#916941"/>
   <path d="M-41 34Q-24 23-9 34T21 35" stroke="#5c4178" stroke-width="2" fill="none"/>
   <g transform="rotate(40) translate(8 -13)">
     <path fill="url(#cyan)" stroke="#efffff" stroke-width="3" d="M0-73Q-32-38-22-6L-13 4-20 3-10 34 0 51 20 17 28-14 18-7 29-24Q20-55 0-73Z"/>
     <path d="M2-67Q30-49 17-3L0 48Z" fill="#77d049"/>
     <path d="M0-58L0 68" fill="none" stroke="#364072" stroke-width="5" stroke-linecap="round"/>
   </g>`,
  gear(-24,-18,.85)+gear(19,15,1.02),
  `<g transform="rotate(8) skewX(-5)">
    <rect x="-65" y="-46" width="130" height="103" rx="5" fill="url(#case)"/>
    <rect x="-62" y="-48" width="119" height="95" rx="3" fill="url(#chrome)" stroke="#342442" stroke-width="5"/>
    <rect x="-55" y="-41" width="105" height="80" rx="2" fill="#faf1e5"/>
    ${dot(-12,0,41,'grooves')}
    <path d="M-12 0L-43 25L-51 10L-12 0L20-23L28-11Z" fill="#fff" opacity=".78"/>
    ${times(5,i=>`<circle r="${37-i*4}" cx="-12" fill="none" stroke="#ddd8fd" opacity=".33"/>`)}
    ${dot(-12,0,14,'pearl')}<circle r="3" cx="-12" fill="#331827"/>
    <path d="M34-24L31-4 11 8" stroke="#392657" stroke-width="7" stroke-linecap="round" fill="none"/>
    <path d="M34-25L31-5 11 7" stroke="#ece9fe" stroke-width="3" fill="none"/>
    ${dot(34,-25,8,'ice')}
  </g>`,
  `<g transform="rotate(-27) skewX(13)">
    <rect x="-59" y="-38" width="117" height="101" rx="10" fill="#542549"/>
    <rect x="-55" y="-39" width="113" height="94" rx="9" fill="url(#paper)"/>
    <path d="M-50 42H56M-51 49H56" stroke="#ddbc90" stroke-width="2"/>
    ${['#16e4fa','#47e890','#fe6693'].map((c,i)=>`<rect x="53" y="${i*24-30}" width="15" height="22" rx="5" fill="${c}"/>`).join('')}
    <rect x="-60" y="-59" width="116" height="98" rx="7" fill="url(#book)" stroke="#c08a43" stroke-width="3"/>
    <path d="M-49-57V37" stroke="#e9be79" stroke-width="4"/>
    ${star(6,-9,42)}
  </g>`
]

const labels = ['新歌','排行','语种','歌星','拼音','手写','设置','欣赏','分类']
const buttons = icons.map((icon,i) =>
  `<g transform="translate(${[165,494,803][i%3]} ${[315,551,777][Math.floor(i/3)]})">
    <g class="icon" transform="scale(${[1.06,1.21,1.05,1.12,1.06,1.14,1,1.02,.98][i]})">${icon}</g>
    ${face(i%3===2?103:85,14,labels[i])}
  </g>`).join('')

const shortcuts = [
  ['主页',`<path d="M-44-1L0-41 44-1H32V36H11V11H-11V36H-32V-1Z" fill="url(#chrome)" stroke="#fff" stroke-width="4"/>`],
  ['气氛',`${dot(-19,-4,22,'pink')}${dot(15,-8,23,'cyan')}${dot(5,11,21,'pearl')}
    <path d="M-20 13L1 41 13 9M4 31L2 43" stroke="#fafbff" stroke-width="3" fill="none"/>`],
  ['场景',`${star(0,0,43,'cyan')}${star(1,0,21,'ice')}`],
  ['幻影',`${dot(0,0,29,'pearl')}${star(8,-4,23)}`],
  ['调音',`<path d="M-21-11H-8L30-37V35L-8 12H-21Z" fill="url(#chrome)" stroke="#ffeced" stroke-width="4"/>
    <rect x="-38" y="-12" width="27" height="26" rx="5" fill="url(#red)"/><path d="M-25 13L-21 36" stroke="#fff" stroke-width="6"/>`],
  ['已点',`<g transform="scale(.65)">${disc()}${star(22,1,34,'cyan')}</g>`],
  ['祝福语',`<path d="M-28-21C-22-43 44-47 41-17Q42 7 26 9L12 22V9H-19Z" fill="url(#gold)"/>
    <path d="M-27 19L-42 33-40 16C-61-18 19-29 22-2Q26 23-27 19Z" fill="url(#pink)"/>
    <path d="M-32 1H8M-31 9H0" stroke="white" stroke-width="3"/>`]
]
const footer = `<rect y="978" width="1112" height="105" fill="#221062" opacity=".44"/>
  <path d="M0 977H1112" stroke="#120b41" stroke-width="6" opacity=".66"/>
  ${shortcuts.map(([name,icon],i)=>`<g transform="translate(${98+147*i} 0)">
    ${face(0,1010,name,'small')}<g class="icon" transform="translate(0 1046) scale(.61)">${icon}</g></g>`).join('')}`

// The reference inset has an illuminated vanishing point below the logo,
// a segmented dial in the distance and streaks converging on the horizon.
const preview = `<g transform="translate(1140 247)" clip-path="url(#video)">
  <rect width="738" height="458" fill="url(#screen)"/>
  <ellipse cx="369" cy="326" rx="307" ry="210" fill="#1d51dd" filter="url(#b18)" opacity=".35"/>
  <g transform="translate(369 350)" fill="none" stroke="#4688fb">
    ${times(10,i=>`<circle r="${87+i*31}" opacity="${.11+(i%3)*.065}" stroke-width="${i%4===0?10:2}"/>`)}
    <circle r="272" stroke-width="29" stroke-dasharray="118 4 16 6 37 22" opacity=".19"/>
    <circle r="316" stroke-width="18" stroke-dasharray="68 25 108 54" opacity=".12"/>
    <circle r="230" stroke-width="7" stroke-dasharray="1 3" opacity=".34"/>
    <circle r="225" stroke-width="4" stroke-dasharray="12 3 14 9 66 38" opacity=".3"/>
    <path d="M-282-64H-256V-80L-239-87A260 260 0 0 1-192-171L-206-185L-164-228L-151-219L-110-245L-110-260L-44-276
      M162-238L185-218L183-194L223-151L249-167L277-94L261-80L276-40" stroke-width="4" opacity=".44"/>
    ${times(26,i=>`<path d="M0-274V-310" transform="rotate(${i*14})" stroke-width="${i%3+1}" opacity=".23"/>`)}
    <circle r="340" stroke-width="16" opacity=".11" filter="url(#b6)"/>
  </g>
  <path d="M0 344H738V458H0Z" fill="url(#floor)"/>
  <g transform="translate(368 343)">
    ${times(39,i=>`<path d="M0 0L${i*34-659} 130L${i*34-652+(i*19%28)} 130Z" fill="${i%5?'#188cfd':'#60f6ff'}" opacity="${.21+i%3*.18}"/>`)}
    <path d="M0 0L-331 141H-281ZM0 0L-193 141H-122ZM0 0L47 141H128ZM0 0L264 141H332Z" fill="url(#beam)" filter="url(#b2)"/>
    <path d="M0 0L-57 143L21 143Z" fill="#5ff9ff" opacity=".55"/>
    ${times(8,i=>`<path d="M-380 ${i*i*1.96}H380" stroke="#65ceff" stroke-width="1.4" opacity=".21"/>`)}
  </g>
  <ellipse cx="363" cy="341" rx="283" ry="23" fill="#20ceff" filter="url(#b18)"/>
  <ellipse cx="363" cy="341" rx="185" ry="10" fill="#48faff" filter="url(#b6)"/>
  <rect x="-20" y="338" width="786" height="9" fill="url(#laser)"/>
  ${[[85,334,9],[152,309,10],[562,320,16],[623,339,19],[353,341,69],[390,345,33]].map(([x,y,r])=>
    `${dot(x,y,r,'flare')}<rect x="${x-r*2}" y="${y-1}" width="${r*4}" height="2" fill="url(#laser)"/>`).join('')}
  <g transform="translate(129 140) scale(2.34)">
    <use href="#wordmark" filter="url(#b12)" opacity=".31"/>
    <use href="#wordmark" filter="url(#b2)" opacity=".40"/>
    <use href="#wordmark"/>
  </g>
  <rect width="738" height="458" fill="url(#scan)" opacity=".3"/>
</g>`
const controls = [
  ['切歌','M-19-14L7 0-19 14ZM10-16H17V16H10Z'],
  ['暂停','M-16-15L14 0-16 15Z'],
  ['重播','M19-14L-7 0 19 14ZM-10-16H-17V16H-10Z'],
  ['原唱','M-18-7H-9L5-18V18L-9 7H-18ZM11-13Q27 0 11 13Q16 0 11-13Z'],
  ['静音','M-18-7H-9L2-18V18L-9 7H-18ZM7-7L10-10 15-4 20-10 23-7 18 0 23 7 20 10 15 4 10 10 7 7 12 0Z']
]
const monitor = `
  <rect x="1103" y="80" width="843" height="66" rx="23" fill="url(#cap)" stroke="#cf78fe" stroke-width="3"/>
  <path d="M1105 144H1920" stroke="#160a30" stroke-width="8"/>
  <rect x="1101" y="151" width="837" height="616" rx="23" fill="url(#panel)" stroke="url(#rim)" stroke-width="6"/>
  <rect x="1108" y="157" width="826" height="604" rx="16" fill="none" stroke="#1a0e3b" stroke-width="3"/>
  <rect x="1109" y="203" width="817" height="528" rx="6" fill="url(#bezel)" stroke="#080616" stroke-width="5"/>
  <path d="M1111 205H1920L1878 248H1140Z" fill="#19162a"/>
  <path d="M1111 205L1140 248V704L1111 731Z" fill="#1b1627"/>
  <path d="M1107 199H1920M1111 728H1920" stroke="#8167ae" stroke-width="2" opacity=".51"/>
  <rect x="1138" y="245" width="742" height="462" rx="4" fill="#15132c" stroke="#42365d" stroke-width="3"/>
  ${preview}
  <rect x="1100" y="856" width="824" height="254" rx="23" fill="url(#panel)" stroke="url(#rim)" stroke-width="5"/>
  <rect x="1104" y="861" width="824" height="118" rx="15" fill="url(#polish)" opacity=".49"/>
  <rect x="1141" y="896" width="736" height="47" rx="19" fill="url(#progress)"/>
  <rect x="1155" y="907" width="704" height="3" rx="2" fill="#bb83b0" opacity=".29"/>
  <rect x="1099" y="976" width="822" height="106" fill="url(#strip)"/>
  <path d="M1101 975H1920" stroke="#080517" stroke-width="4"/>
  ${controls.map(([title,path],i)=>`<g transform="translate(${1149+i*120} 1034)">
    <path d="${path}" fill="white" stroke="#d0c4fa" stroke-width="2"/>
    ${face(27,11,title,'control')}
  </g>`).join('')}
  <g transform="translate(1758 1034)">
    <path d="M-14 0H14M96 0H124M110-14V14" fill="none" stroke="#edeaff" stroke-width="6"/>
    ${face(28,11,'音量','control')}
  </g>
`

const html = `<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<style>
  /* Pad the screen in the colour of its physical bezel. At an oblique angle
     a repeating texture sampler otherwise picks up cyan from the far edge. */
  body{margin:5px 8px;overflow:hidden;background:#0a0b15}
  svg{display:block;background:
    radial-gradient(ellipse 40% 56% at 11% -3%,#fff 3%,#caffff 19%,#21f3f8 48%,transparent 100%),
    radial-gradient(ellipse 50% 78% at 23% 9%,#10cdfb 14%,#5065d8 46%,#5327bd 69%,transparent 100%),
    linear-gradient(139deg,#273f9f 0%,#3b13b4 53%,#251064 79%,#1b0c41)}
  text{font-family:"Microsoft YaHei","Noto Sans SC",sans-serif}
  .icon{filter:drop-shadow(3px 6px 4px #27145b68) drop-shadow(-1px -1px 3px #fff6)}
  .menu,.small,.heading,.control{fill:#fff;font-weight:800;letter-spacing:4px;
    paint-order:stroke;stroke:#35236a5e;stroke-width:2px;
    text-shadow:1px 3px 4px #18105cbb,0 0 10px #d8ecff55}
  .menu{font-size:40px;letter-spacing:3px}
  .heading{font-size:35px;letter-spacing:2px}
  .control{font-size:26px;letter-spacing:1px}
  .small{text-anchor:middle;font-size:28px;letter-spacing:2px}
</style><body><svg xmlns="http://www.w3.org/2000/svg" width="1904" height="1070" viewBox="0 0 1920 1080">
  <defs>${defs}</defs>${background}${buttons}${footer}${monitor}
</svg></body></html>`

await mkdir(new URL('../.work/',import.meta.url),{recursive:true})
const browser = await launchBrowser()
try {
  const page = await browser.newPage({viewport:{width:1920,height:1080},deviceScaleFactor:1})
  await page.setContent(html)
  await page.evaluate(()=>document.fonts.ready)
  await page.screenshot({path:fileURLToPath(output),type:'png'})
} finally {
  await browser.close()
}
