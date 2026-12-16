// Resolve fonts identically in artwork, proof frames and subtitle-only renders.
function stack(role,withDefault=true){
  const names=[role.family,...(role.fallback??[])]
  return names.map(n=>'"'+n+'"').join(',')+(withDefault?',sans-serif':'')
}
export async function prepareType(film,mode=film.mode??'clean'){
  const files=film.fonts??[],loaded=[]
  for(const spec of files){
    const {family,file,weight='400',style='normal'}=spec
    if(!family||!file||/[",\\]/.test(family)||/^(\/|\w+:)|(^|\/)\.\.(\/|$)/.test(file))
      throw Error('Use a project-relative font file and a simple family name')
    const url=new URL(file,location.href)
    if(url.origin!==location.origin)throw Error('Use a local font file')
    const response=await fetch(url.href)
    if(!response.ok)throw Error('Missing font file '+file)
    const face=await new FontFace(family,await response.arrayBuffer(),{weight:String(weight),style}).load()
    document.fonts.add(face)
    loaded.push({file,family,weight:face.weight,style:face.style,status:face.status})
  }
  await document.fonts.ready
  const roles={},langs=mode==='dual'?(film.languages??['en','zh']):mode==='clean'?[]:[mode]
  const g=document.createElement('canvas').getContext('2d')
  for(const [name,role] of Object.entries(film.type??{})){
    const {family,weight=400,style='normal',tracking=0,fallback=[]}=role
    const samples=[role.sample??'']
    for(const [index,lang] of langs.entries()){
      if(name!==(index&&film.type.secondary?'secondary':'caption'))continue
      for(const row of film.cues??[])if(!row.omit?.includes(lang))samples.push(row[lang])
    }
    const sample=samples.join(' ').trim()||'Aa 0123'
    if(!family||/[",\\]/.test(family)||!Number.isFinite(tracking)||!Number.isFinite(weight)||weight<1||weight>1000)
      throw Error('Invalid type role '+name)
    if(!Array.isArray(fallback))throw Error('Use an array of bundled families for '+name+' fallback')
    for(const face of [family,...fallback]){
      if(!loaded.some(f=>{
        const bounds=f.weight.split(' ').map(Number)
        return f.family===face && f.style===style && weight>=bounds[0] && weight<=bounds.at(-1)
      }))throw Error('Bundle the requested file, style and weight for '+name+' ('+face+' '+weight+')')
    }
    const font=style+' '+weight+' 48px '+stack(role,false)
    await document.fonts.load(font,sample)
    function measure(fallback,content){
      g.font=font+','+fallback
      return g.measureText(content).width
    }
    const suspect=[...new Set([...sample])].filter(ch=>ch.trim()&&Math.abs(measure('serif',ch)-measure('monospace',ch))>.005)
    if(suspect.length&&!role.allowSystemFallback)
      throw Error('Possible missing glyphs for '+name+' in '+family+' '+suspect.join(''))
    const span=document.createElement('span')
    span.dataset.filmProbe=String(Object.keys(roles).length)
    span.textContent=sample
    span.style.cssText='position:fixed;left:0;top:0;opacity:0;white-space:pre-wrap;overflow-wrap:anywhere;pointer-events:none'
    span.style.font=font+',sans-serif'
    span.style.fontSynthesis='none'
    document.body.append(span)
    span.getBoundingClientRect()
    roles[name]={family,fallback,weight,style,tracking,sampleWidthAt48px:measure('sans-serif',sample)}
  }
  return {loaded,roles}
}
export function captionFont(film,index,size){
  const t=film.titles??{},roles=film.type??{}
  const role=(index?roles.secondary:roles.caption)??roles.caption
  const family=role?stack(role):(index?t.secondaryFont:null)??t.font??'system-ui,sans-serif'
  const weight=role?.weight??(index?t.secondaryWeight??450:t.weight??500)
  const tracking=role?.tracking??(index?t.secondaryTracking:null)??t.tracking??0
  return {font:(role?.style??'normal')+' '+weight+' '+size+'px '+family,spacing:tracking*size+'px'}
}

// Probe equivalent DOM runs in Chromium, including every active caption.
// Report the actual fonts used by the browser and reject accidental system fallback.
export async function verifyFonts(page,report,film){
  if(!Object.keys(report.roles).length)return
  const cdp=await page.context().newCDPSession(page)
  try{
    await cdp.send('DOM.enable')
    await cdp.send('CSS.enable')
    const {root}=await cdp.send('DOM.getDocument')
    for(const [i,name] of Object.keys(report.roles).entries()){
      const selector='[data-film-probe="'+i+'"]'
      const {nodeId}=await cdp.send('DOM.querySelector',{nodeId:root.nodeId,selector})
      const {fonts}=await cdp.send('CSS.getPlatformFontsForNode',{nodeId})
      if(!fonts.length)throw Error('No rendered glyphs for '+name+'. Check the sample and the font files.')
      report.roles[name].renderedFonts=fonts
      const fallback=fonts.filter(f=>!f.isCustomFont).map(f=>f.familyName)
      if(fallback.length&&!film.type[name].allowSystemFallback)
        throw Error('Unexpected system fallback for '+name+': '+fallback.join(', ')+'. Bundle a covering font or inspect the role.')
    }
  }finally{
    await page.evaluate(()=>document.querySelectorAll('[data-film-probe]').forEach(el=>el.remove()))
    await cdp.detach()
  }
}
