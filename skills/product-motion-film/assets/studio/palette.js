// Use observed foreground and background colors. A missing product accent leaves neutral ink.
const gray=x=>[x,x,x]
function rgb(value){
  if(typeof value!=='string')return null
  const m=/^#([\da-f]{3}|[\da-f]{6})$/i.exec(value)
  if(!m)return null
  const h=m[1].length===3?[...m[1]].map(x=>x+x).join(''):m[1]
  return [0,2,4].map(i=>parseInt(h.slice(i,i+2),16))
}
const hex=arr=>'#'+arr.map(k=>Math.round(k).toString(16).padStart(2,'0')).join('')
function luminance(s){
  const [r,g,b]=s.map(c=>c/255<=.04045?c/3294.6:((c/255+.055)/1.055)**2.4)
  return .2126*r+.7152*g+.0722*b
}
function ratio(a,b){
  const A=luminance(a)+.05,B=luminance(b)+.05
  return Math.max(A,B)/Math.min(A,B)
}
function blend(a,b,x){return a.map((v,i)=>Math.round(v+(b[i]-v)*x))}
function worst(a,b,matte){
  let score=Infinity
  for(let i=0;i<=16;i++)score=Math.min(score,ratio(blend(a,b,i/16),matte))
  return score
}
export function captionColors(film,cue={},index=1){
  const {titles={}}=film
  const brand=film.brand??{}
  // Declaring a brand, even an empty one, opts out of old project accents.
  const legacy=film.brand===undefined
  const dark=!!cue.dark
  const colors=dark?(titles.dark??['#fff','#f7f7f7']):(titles.light??['#151515','#262626'])
  if(!Array.isArray(colors)||!colors[index]||typeof colors[index]!=='string')
    throw Error('Provide a pair of caption ink colors at frame '+cue.in)
  const base=colors[index]
  const selected=(cue.sweep??titles.sweep)===false?null:
    cue.sweepColor??(dark?brand.onDark:brand.onLight)??brand.accent??
      (legacy?(dark?titles.nightAccent:titles.accent):null)??null
  const bg=cue.surface??(dark?titles.darkSurface:titles.lightSurface)??(dark?'#202020':'#f8f8f8')
  const target=titles.minContrast??4.5
  if(!Number.isFinite(target)||target<1||target>21)throw Error('Invalid caption contrast target')
  const matte=rgb(bg),color=rgb(selected??base),ink=rgb(base)
  // Preserve older custom CSS colors. Automatic contrast adjustment needs opaque sRGB hex.
  if(!matte||!color||!ink){
    if(cue.surface||cue.sweepColor||brand.onDark||brand.onLight||brand.accent||titles.darkSurface||titles.lightSurface)
      throw Error('Use #rgb or #rrggbb for brand, caption and surface colors at frame '+cue.in)
    return {base,accent:selected}
  }
  const pole=gray(dark?255:0)
  if(ratio(pole,matte)<target) throw Error('Choose a different caption polarity or a local backing at frame '+cue.in)
  function adjust(c,other=null){
    for(let k=0;k<=100;k++){
      const v=blend(c,pole,k*.01)
      if((other?worst(other,v,matte):ratio(v,matte))>=target)return v
    }
    return other??pole
  }
  const normal=adjust(ink),peak=selected?adjust(color,normal):normal
  return {base:hex(normal),accent:hex(peak)===hex(normal)?null:hex(peak),surface:bg,
    estimatedContrast:Number(worst(normal,peak,matte).toFixed(2))}
}
