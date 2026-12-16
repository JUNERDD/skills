import {captionFont} from './type.js'
import {captionColors} from './palette.js'
import {unit, ease} from './motion.js'

export const tidy = s => (s??'').trim().replace(/[.\u3002\uFF0E\uFF61\u00B7\u2026\u22EF,\uFF0C\s]+$/u,'')
export function captions(canvas,film,width,mode) {
  const [W,H]=film.stage??[1920,1080], style=film.titles??{}
  const scale=width/W, margin=style.margin??(H>W?H*.15:60)
  const primary=style.size??(H>W?42:32.5), secondary=style.secondary??primary*.86
  const gap=Math.max(primary,secondary)*1.32
  const top=gap, lowerY=gap*2, depth=lowerY+margin
  if(margin<gap*.65 || depth>H) throw Error('Check caption size and bottom margin')
  canvas.width=width
  canvas.height=2*Math.ceil(depth*scale/2)
  const g=canvas.getContext('2d')
  const langs=mode==='dual'?(film.languages??['en','zh']):[mode]
  const rows=film.cues.flatMap(({in:a,out:b,dark,omit=[],...text})=>langs.flatMap((lang,index)=>{
    if (omit.includes(lang)) return []
    const str=tidy(text[lang])
    if(!str) throw Error('Missing '+lang+' at frame '+a)
    const lower=langs.length===1||index===1
    const {font,spacing}=captionFont(film,index,index?secondary:primary)
    g.font=font;g.letterSpacing=spacing
    const w=g.measureText(str).width
    if(w>W*(style.maxWidth??.83)) throw Error('Split caption before rendering at frame '+a+' '+str)
    const {base,accent}=captionColors(film,{in:a,dark,...text},Number(lower))
    const y=langs.length>1&&omit.length?gap*1.5:lower?lowerY:top
    return [{a,b,str,font,spacing,w,base,accent,y,dark,lang,delay:index*.025}]
  }))
  const paint=f=>{
    g.resetTransform();g.clearRect(0,0,canvas.width,canvas.height)
    g.setTransform(scale,0,0,scale,0,canvas.height-depth*scale)
    for (const {a,b,str,font,spacing,w,base,accent,y,dark,delay} of rows) {
      if(f<a||f>=b) continue
      const t=(f-a)/film.fps-delay, d=(b-a)/film.fps, end=(b-f)/film.fps
      const fast=d<1.14, p=unit((t-.035)/Math.min(.43+str.length*.018,d*.67))
      const lift=(fast?4:7)*(1-unit(t/(fast?.135:.21)))**3
      g.save()
      g.font=font; g.letterSpacing=spacing; g.textAlign='center'; g.textBaseline='middle'
      g.globalAlpha=ease(t,0,fast?.072:.104)*ease(end,0,.085)
      g.fillStyle=base
      if (p>0 && p<1 && accent) {
        const r=Math.min(style.sweepWidth??146,Math.max(54,w*.32))
        const x=W/2-w/2-r+(w+2*r)*(.54*p+.46*ease(p,0,1))
        const band=g.createLinearGradient(x-r,0,x+r,0)
        band.addColorStop(0,base); band.addColorStop(.4,accent); band.addColorStop(.6,accent); band.addColorStop(1,base)
        g.fillStyle=band
      }
      if(dark){g.shadowColor='#00000077'; g.shadowBlur=6*scale; g.shadowOffsetY=2*scale}
      g.fillText(str,W/2,y+lift)
      g.restore()
    }
  }
  // Record pixels inside real strokes once per line. A still stencil is valid
  // only after the lift and before the exit. Keep positions in final pixels.
  paint.coverage=(first,last)=>{
    const mask=document.createElement('canvas')
    mask.width=width;mask.height=canvas.height
    const c=mask.getContext('2d',{willReadFrequently:true})
    const lines=[]
    for(const {a,b,str,font,spacing,y,delay,lang,base,accent} of rows){
      if(a>=last||b<=first)continue
      const fast=(b-a)/film.fps<1.14
      const from=Math.max(first,a+Math.ceil(film.fps*(delay+(fast?.135:.21))))
      const until=Math.min(last,b-Math.ceil(film.fps*.085)+1)
      const row={lang,cue:a,from:from-first,until:until-first,base,accent}
      if(from>=until){lines.push({...row,reason:'No settled frames'});continue}
      c.resetTransform();c.clearRect(0,0,width,mask.height)
      c.setTransform(scale,0,0,scale,0,mask.height-depth*scale)
      c.font=font;c.letterSpacing=spacing;c.textAlign='center';c.textBaseline='middle'
      c.fillStyle='white';c.fillText(str,W/2,y)
      const data=c.getImageData(0,0,width,mask.height).data
      const inside=[]
      for(let k=3;k<data.length;k+=4)if(data[k]>=242)inside.push((k-3)/4)
      const count=Math.min(768,inside.length)
      const offsets=Array.from({length:count},(_,i)=>inside[Math.floor((i+.5)*inside.length/count)])
      lines.push({...row,offsets,...(count<12?{reason:'Too few opaque stroke pixels'}:{})})
    }
    return {version:1,width,height:H*scale,strip:mask.height,fps:film.fps,frames:last-first,first,lines}
  }
  return paint
}
