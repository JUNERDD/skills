// Durations below are seconds. All functions are seekable, including reverse seeks.
export const unit = x => Math.min(1, Math.max(0, x))
export const mix = (a,b,u) => a+(b-a)*u
export const phase = (t,a,b) => unit((t-a)/(b-a))
export const smooth = u => unit(u)**2*(3-2*unit(u))
export const ease = (t,a,b) => smooth(phase(t,a,b))

// Monotone cubic Hermite. Preserve the derivative through a waypoint, brake on reversal.
// A third value overrides the slope in units/s. Use only for matched cut velocities.
export function path(points) {
  if (points.length < 2 || points.some(([t,v],i)=>!Number.isFinite(t+v) || (i && t<=points[i-1][0])))
    throw Error("Path needs at least two ordered, distinct times")
  const slopes = points.slice(1).map(([t,v],i)=>(v-points[i][1])/(t-points[i][0]))
  const tangent = points.map(([, ,override], i)=>{
    if (override != null) return override
    const a=slopes[i-1], b=slopes[i]
    return a*b>0 ? 2*a*b/(a+b) : 0
  })
  return time=>{
    if (time<=points[0][0]) return points[0][1]
    let j=1
    while(j<points.length && time>=points[j][0]) j++
    if(j===points.length) return points.at(-1)[1]
    const [a,x]=points[j-1], [b,y]=points[j], u=(time-a)/(b-a)
    return mix(x,y,smooth(u)) + (b-a)*u*(1-u)*((1-u)*tangent[j-1]-u*tangent[j])
  }
}

// Each row is [arrive, depart, ...values] in seconds. A zero-duration
// stop is a waypoint. Positive spans hold all channels, including rotation.
// Only the camera or container samples this track. Keep content on scene time.
export function poseTrack(rows) {
  const size = rows?.[0]?.length
  if (!Array.isArray(rows) || !rows.length || !(size >= 3)) throw Error('A pose needs times and values')
  const points = []
  for (const row of rows) {
    if (!Array.isArray(row) || row.length !== size || !row.every(Number.isFinite))
      throw Error('Use the same finite channels for every pose')
    const [arrive,depart,...values] = row
    if (depart < arrive || (points.length && arrive <= points.at(-1)[0]))
      throw Error('Leave time to travel between ordered poses')
    points.push([arrive,...values])
    if (depart > arrive) points.push([depart,...values])
  }
  const tracks = points.length === 1 ? null :
    points[0].slice(1).map((_,i)=>path(points.map(row=>[row[0],row[i+1]])))
  return time => {
    if (!Number.isFinite(time)) throw Error('Expected a finite sample time')
    return tracks ? tracks.map(track=>track(time)) : points[0].slice(1)
  }
}

// First-pass timings from the reference study. Endpoints are exact.
export const reveal = path([[0,0],[.08,.58],[.16,.85],[.30,.96],[.46,1]])
export const focus = path([[0,0],[.14,.10],[.24,.45],[.32,.77],[.46,.94],[.64,1]])
export function damp(u,k=8) {
  const h=x=>1-(1+k*x)*Math.exp(-k*x)
  return h(unit(u))/h(1)
}
export function press(t,hit) {
  const d=t-hit
  return ease(d,-.068,0)-ease(d,0,.11)-.12*Math.sin(Math.PI*phase(d,.066,.205))**2
}
export function group(g,x,y,scale,alpha,draw) {
  if(alpha<=0 || scale<=0) return
  g.save()
  try {
    g.translate(x,y); g.scale(scale,scale); g.globalAlpha*=unit(alpha); draw()
  } finally { g.restore() }
}
export function box(g,x,y,w,h,r,fill) {
  g.beginPath(); g.roundRect(x,y,w,h,r); g.fillStyle=fill; g.fill()
}

// One fixed-width slot. Overshoot the baseline only, never the value.
export function roll(g,from,to,u,x,y,pitch,width) {
  u=unit(u)
  const p=from===to?0:1-(1+6*u)*Math.exp(-8*u)*(1-u)+.069*Math.sin(Math.PI*phase(u,.28,1))**2
  g.save()
  g.beginPath(); g.rect(x-width/2,y-pitch/2,width,pitch); g.clip()
  g.textAlign="center"; g.textBaseline="middle"
  g.fillText(String(from),x,y-pitch*p)
  if (from!==to) g.fillText(String(to),x,y+pitch*(1-p))
  g.restore()
}

// Set font first. Pre-layout each line once after fonts load. Keep the whole text
// run shaped, clipping at grapheme boundaries. For joined scripts choose 'word'.
export function ink(g,text,maxWidth,locale='en',granularity='grapheme') {
  const font=g.font, w=g.measureText(text).width
  if(w>maxWidth || !text.trim()) throw Error('Check text width '+w+'/'+maxWidth+' '+text)
  const units=[...new Intl.Segmenter(locale,{granularity}).segment(text)]
  const words=[...new Intl.Segmenter(locale,{granularity:'word'}).segment(text)]
  const px=i=>g.measureText(text.slice(0,i)).width
  const stops=units.map(({segment,index})=>{
    const word=words.find(a=>index>=a.index && index<a.index+a.segment.length)
    return [px(word.index),px(index+segment.length)]
  })
  return (ctx,x,y,p,base,accent=null)=>{
    if(p<=0) return x
    const i=Math.min(stops.length-1,Math.floor(unit(p)*stops.length))
    const [left,right]=stops[i]
    ctx.save()
    ctx.font=font; ctx.textAlign='left'; ctx.textBaseline='middle'
    const em=ctx.measureText('M').width*2
    ctx.beginPath(); ctx.rect(x-em,y-em,right+em+(p>=1?em:0),2*em); ctx.clip()
    if(p>=1 || !accent) ctx.fillStyle=base
    else {
      const color=ctx.createLinearGradient(x,0,x+w,0)
      color.addColorStop(unit(left/w),base); color.addColorStop(unit(left/w),accent)
      ctx.fillStyle=color
    }
    ctx.fillText(text,x,y)
    ctx.restore()
    return x+right
  }
}
