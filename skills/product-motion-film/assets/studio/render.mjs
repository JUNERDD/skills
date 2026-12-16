import {chromium} from 'playwright-core'
import {spawn,execFileSync} from 'node:child_process'
import {once} from 'node:events'
import {readFileSync,writeFileSync,existsSync,mkdirSync,realpathSync,copyFileSync} from 'node:fs'
import {parseArgs} from 'node:util'
import {resolve,sep,dirname} from 'node:path'
import {fileURLToPath} from 'node:url'
import {tidy} from './titles.js'
import {verifyFonts} from './type.js'

const root=dirname(fileURLToPath(import.meta.url))
process.chdir(root)
const {values:v,positionals}=parseArgs({allowPositionals:true,options:{
  width:{type:'string'},mode:{type:'string'},range:{type:'string'},
  proof:{type:'string'},samples:{type:'string',default:'3'},reuse:{type:'string'},silent:{type:'boolean'}
}})
if(!existsSync('film.json')) throw Error('Create film.json and your scene.js first. See references/studio.md in product-motion-film.')
const film=JSON.parse(readFileSync('film.json'))
film.stage??=[1920,1080]
const {fps,frames,cues=[],stage}=film
v.mode??=film.mode??'clean'
const [out]=positionals, width=Number(v.width??stage[0]), height=width*stage[1]/stage[0], samples=Number(v.samples)
const [first,last]=(v.range||'0:'+frames).split(':').map(Number)
const proof=v.proof?.split(',').map(Number)
function check(ok,why){if(!ok) throw Error(why)}
check(out&&positionals.length===1,'node render.mjs NEW_DIR [--mode dual|en|zh|clean] [--width 960] [--range 0:120] [--samples 1] [--proof 0,90] [--reuse clean.mp4] [--silent]')
check([width,height].every(x=>x%2===0&&x>=180)&&stage.every(x=>Number.isFinite(x)&&x>0),'Check stage and size (even pixels)')
check([fps,frames,first,last,samples].every(Number.isInteger)&&fps>0&&samples>0&&first>=0&&first<last&&last<=frames,'Invalid fps, frames, range or samples')
check(!proof || proof.every(i=>Number.isInteger(i)&&i>=first&&i<last),'Proof outside range')
check(!v.reuse || !proof && !v.silent,'Reuse takes audio from its clean master')
check(!existsSync(out),'Use a new directory to preserve previous versions')
const langs=v.mode==='dual'?(film.languages??['en','zh']):v.mode==='clean'?[]:[v.mode]
check((v.mode!=='dual'||langs.length===2) && new Set(langs).size===langs.length && (!langs.length || cues.length),'Check languages and cues')
check(!film.chapters || film.chapters.every(([i,label],j)=>Number.isInteger(i)&&i<frames&&
  (j?i>film.chapters[j-1][0]:i===0)&&typeof label==='string'),'Chapters must start at 0, in frame order')
let prev=0
for(const row of cues) {
  const {in:a,out:b}=row
  check(Number.isInteger(a)&&Number.isInteger(b)&&a>=prev&&a<b&&b<=frames,'Overlapping or out-of-range cue '+a)
  for(const l of langs) check(tidy(row[l]),'Missing subtitle '+l+' at '+a)
  prev=b
}
function probe(file){
  return JSON.parse(execFileSync('ffprobe',['-v','error','-show_streams','-of','json',resolve(file)])).streams
}
function verify(file){
  const tracks=probe(file), video=tracks.find(t=>t.codec_type==='video')
  const [n,d]=video.avg_frame_rate.split('/').map(Number)
  check(video.width===width && video.height===height && Number(video.nb_frames)===last-first && n/d===fps,'Mismatch in '+file)
}
if(v.reuse) verify(v.reuse)
if(!proof&&!v.reuse&&!v.silent) {
  check(film.mix&&existsSync(film.mix),'Prepare the final audio mix first or use --silent for testing')
  const audio=probe(film.mix).find(t=>t.codec_type==='audio')
  check(Math.abs(Number(audio?.duration)-frames/fps)<1/fps,'Mix duration must match the full film')
}
const stamp=f=>new Date(Math.round(f*1000/fps)).toISOString().slice(11,23).replace('.',',')
const srt=cues.filter(c=>c.out>first&&c.in<last).map((row,i)=>[
  i+1,stamp(Math.max(0,row.in-first))+' --> '+stamp(Math.min(last,row.out)-first),...new Set(langs.map(l=>tidy(row[l]))),''
].join('\n')).join('\n')
const file=name=>resolve(out,name)
mkdirSync(out,{recursive:true})
const browser=await chromium.launch({
  ...(process.env.CHROME?{executablePath:process.env.CHROME}:{channel:'chrome'}),
  args:['--enable-unsafe-swiftshader']
})
try {
  const page=await browser.newPage({serviceWorkers:'block'})
  const errors=[]
  // A shader can fail without a page exception and leave a plausible, incomplete frame.
  page.on('console',msg=>{if(msg.type()==='error') errors.push(msg.text())})
  page.on('pageerror',e=>errors.push(e.message))
  const host='https://studio.invalid'
  await page.route('**/*',async route=>{
    const url=new URL(route.request().url())
    if(url.origin!==host) return route.abort()
    if(url.pathname==='/') return route.fulfill({contentType:'text/html',body:
      '<!doctype html><meta charset="utf-8"><script type="importmap">{"imports":{"three":"/node_modules/three/build/three.module.js","three/addons/":"/node_modules/three/examples/jsm/"}}</script>'})
    let path
    try {path=realpathSync('.'+decodeURIComponent(url.pathname))}catch{return route.abort()}
    if(!path.startsWith(root+sep)) return route.abort()
    return route.fulfill({path})
  })
  await page.goto(host)
  const typeReport=await page.evaluate(async ({film,width,height,samples,mode,onlyTitles})=>{
    const make=()=>Object.assign(document.createElement('canvas'),{width,height})
    const art=make(), title=make(), temp=make()
    const ctx=art.getContext('2d',{alpha:false}), layer=temp.getContext('2d',{alpha:false})
    const typeReport=await (await import('/type.js')).prepareType(film,mode)
    const scene=onlyTitles?null:await (await import('/scene.js')).setup(film,width)
    await document.fonts.ready
    const paint=mode==='clean'?null:(await import('/titles.js')).captions(title,film,width,mode)
    const fps=film.fps, scale=width/(film.stage?.[0]??1920)
    window.frame=(i,kind)=>{
      const t=i/fps
      if(kind!=='titles'){
        const n=scene.samples?.(t,samples)??samples
        if(!Number.isInteger(n)||n<1) throw Error('Invalid sample count at '+i)
        for(let k=0;k<n;k++) {
          const s=Math.max(0,Math.min((film.frames-1)/fps,t+((k+.5)/n-.5)*(film.shutter??.44)/fps))
          layer.reset(); layer.scale(scale,scale); scene.draw(layer,s,t)
          ctx.globalAlpha=1/(k+1); ctx.drawImage(temp,0,0)
        }
        ctx.globalAlpha=1
        ctx.save(); ctx.scale(scale,scale); scene.sharp?.(ctx,t); ctx.restore()
      }
      if(kind!=='art' && paint) {
        paint(i)
        if(kind==='proof') ctx.drawImage(title,0,height-title.height)
      }
      return (kind==='titles'?title:art).toDataURL('image/png').split(',')[1]
    }
    window.sampleCaptionMap=(first,last)=>paint?.coverage(first,last)
    return typeReport
  },{film,width,height,samples,mode:v.mode,onlyTitles:!!v.reuse})
  if(langs.length){
    const map=await page.evaluate(([a,b])=>window.sampleCaptionMap(a,b),[first,last])
    writeFileSync(file('caption-map.json'),JSON.stringify(map)+'\n')
  }
  await verifyFonts(page,typeReport,film)
  if(typeReport.loaded.length)writeFileSync(file('type-report.json'),JSON.stringify(typeReport,null,2)+'\n')
  async function get(i,kind){
    const data=await page.evaluate(([i,k])=>window.frame(i,k),[i,kind])
    check(!errors.length,errors.join('\n'))
    return Buffer.from(data,'base64')
  }
  async function encode(kind,args){
    const proc=spawn('ffmpeg',['-nostdin','-v','error','-n','-f','image2pipe','-framerate',String(fps),'-c:v','png','-i','pipe:0',...args],{stdio:['pipe','ignore','inherit']})
    const closed=once(proc,'close')
    let failed
    proc.stdin.on('error',err=>{failed=err})
    try{
      for(let i=first;i<last;i++){
        const data=await get(i,kind)
        if(failed||proc.stdin.destroyed) throw failed||Error('Encoder closed')
        if(!proc.stdin.write(data)) await new Promise((ok,fail)=>{
          function cleanup(){proc.stdin.off('drain',ready);proc.stdin.off('close',stop)}
          function ready(){cleanup();ok()}
          function stop(){cleanup();fail(Error('Encoder closed'))}
          proc.stdin.once('drain',ready);proc.stdin.once('close',stop)
        })
        if((i-first)%(fps*4)===0) console.log(kind,i,'/',last)
      }
      proc.stdin.end()
      check((await closed)[0]===0&&!failed,'FFmpeg failed')
    } finally {if(proc.exitCode===null) proc.kill()}
  }
  const codec=['-c:v','libx264','-preset','veryfast','-threads','4','-crf','14','-g',String(fps),'-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart']
  const convert='scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p'
  const clean=file('clean.mp4')
  if(proof){
    for(const i of proof) writeFileSync(file(i+'.png'),await get(i,'proof'))
  } else {
    if(v.reuse) copyFileSync(v.reuse,clean)
    else {
      const audio=v.silent?['-an']:['-ss',String(first/fps),'-t',String((last-first)/fps),'-i',resolve(film.mix),'-map','0:v','-map','1:a:0','-ar','48000','-c:a','aac','-b:a','256k']
      await encode('art',[...audio,'-vf',convert,...codec,clean])
      verify(clean)
    }
    if(langs.length){
      writeFileSync(file('film.srt'),srt+'\n')
      const filter='[1:v]scale=in_color_matrix=bt709:in_range=tv,format=rgb24[base];[base][0:v]overlay=0:H-h:format=rgb:shortest=1,'+convert+'[v]'
      await encode('titles',['-i',clean,'-filter_complex_threads','2','-filter_complex',filter,'-map','[v]','-map','1:a?','-c:a','copy',...codec,file('film.mp4')])
      verify(file('film.mp4'))
    }
    const timeline={fps,count:last-first,video:langs.length?'film.mp4':'clean.mp4',chapters:(film.chapters||[]).filter(([at])=>at<last).map(([at,label])=>[Math.max(0,at-first),label]).filter(([a],i,all)=>all[i+1]?.[0]!==a)}
    const json=JSON.stringify(timeline).replaceAll('<','\\u003c')
    writeFileSync(file('review.html'),readFileSync('review.html','utf8').replace('/*TIMELINE*/null',()=>json))
  }
} finally {await browser.close()}
