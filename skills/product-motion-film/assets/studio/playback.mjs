// Play the exported edit at 1x. Loopback serves only the requested media to this isolated player.
import {chromium} from 'playwright-core'
import {createReadStream,existsSync,writeFileSync,mkdirSync,statSync} from 'node:fs'
import {join} from 'node:path'
import {createServer} from 'node:http'
import {randomUUID} from 'node:crypto'
import {once} from 'node:events'

const [source,out]=process.argv.slice(2)
if(!source||!out||!existsSync(source)||existsSync(out))throw Error('node playback.mjs INPUT.mp4 NEW_DIRECTORY')
const size=statSync(source).size, key='/'+randomUUID()
const server=createServer((req,res)=>{
  if(req.url===key) {
    res.writeHead(200,{'Content-Type':'text/html','Cache-Control':'no-store'})
    return res.end('<!doctype html><video playsinline preload="auto" src="'+key+'.mp4"></video>')
  }
  if(req.url!==key+'.mp4'||!['HEAD','GET'].includes(req.method)) {res.writeHead(404);return res.end()}
  const range=req.headers.range, match=range?.match(/^bytes=(\d+)-(\d*)$/i)
  const start=match?Number(match[1]):0, end=match?.[2]?Math.min(size-1,Number(match[2])):size-1
  if(range&&!match || start>end){res.writeHead(416,{'Content-Range':'bytes */'+size});return res.end()}
  res.writeHead(range?206:200,{'Accept-Ranges':'bytes','Content-Type':'video/mp4','Content-Length':end-start+1,
    ...range?{'Content-Range':'bytes '+start+'-'+end+'/'+size}:{}})
  if(req.method==='HEAD') return res.end()
  const stream=createReadStream(source,{start,end})
  res.on('close',()=>stream.destroy())
  stream.on('error',e=>res.destroy(e)).pipe(res)
})
const browser=await chromium.launch({...process.env.CHROME?{executablePath:process.env.CHROME}:{channel:'chrome'},
  args:['--mute-audio','--autoplay-policy=no-user-gesture-required']})
try{
  server.listen(0,'127.0.0.1')
  await once(server,'listening')
  const page=await browser.newPage({serviceWorkers:'block'})
  await page.goto('http://127.0.0.1:'+server.address().port+key,{waitUntil:'domcontentloaded'})
  page.on('console',m=>{if(m.text().startsWith('Review '))console.log(m.text())})
  const stats=await page.evaluate(async()=>{
    const v=document.querySelector('video')
    if(v.error)throw Error(v.error.message)
    if(!v.readyState)await new Promise((yes,no)=>{v.onloadedmetadata=yes;v.onerror=()=>no(Error(v.error.message))})
    const {duration,videoWidth:w,videoHeight:h}=v
    const audio=new AudioContext({latencyHint:'playback',sampleRate:48000}), wave=audio.createAnalyser(), data=new Float32Array(1024)
    wave.fftSize=data.length
    const source=audio.createMediaElementSource(v)
    source.connect(wave);wave.connect(audio.destination)
    await audio.resume()
    const n=Math.min(36,Math.max(4,Math.ceil(duration*3))), sheets=[]
    function sheet(count){
      const cols=w<h?Math.min(count,8):Math.min(count,5),rows=Math.ceil(count/cols)
      const a=w<h?180:320,b=Math.max(1,Math.round(a*h/w))
      const c=Object.assign(document.createElement('canvas'),{width:cols*a,height:rows*b})
      const g=c.getContext('2d',{willReadFrequently:true})
      sheets.push(c)
      return (i,t)=>{
        const x=a*(i%cols),y=b*Math.floor(i/cols)
        g.drawImage(v,x,y,a,b)
        g.fillStyle='#000a';g.fillRect(x,y,51,16)
        g.fillStyle='#fff';g.font='11px monospace';g.fillText(t.toFixed(2),x+3,y+12)
      }
    }
    const overview=sheet(n),times=[],detail=[],levels=[],gaps=[]
    let count=0,prev=-1,draw
    function sample(now,{mediaTime:t}){
      if(t>=Math.floor(prev/5)*5+5)console.log('Review '+t.toFixed(2)+' s of '+duration.toFixed(2)+' s')
      count++
      if(prev>=0 && t-prev>.1)gaps.push([prev,t])
      prev=t
      if(t>=times.length*duration/n&&times.length<n){overview(times.length,t);times.push(+t.toFixed(4))}
      if(t>=detail.length*.5){
        if(detail.length%20===0)draw=sheet(20)
        draw(detail.length%20,t)
        detail.push(+t.toFixed(4))
      }
      if(t>=levels.length*.1){
        wave.getFloatTimeDomainData(data)
        let peak=0
        for(const x of data)peak=Math.max(peak,Math.abs(x))
        levels.push([+t.toFixed(4),+peak.toFixed(5)])
      }
      if(!v.ended)v.requestVideoFrameCallback(sample)
    }
    v.requestVideoFrameCallback(sample)
    const done=new Promise((yes,no)=>{
      v.onended=()=>yes()
      v.onerror=()=>no(Error(v.error.message))
      setTimeout(()=>no(Error('Playback timed out at '+v.currentTime+' of '+duration+' s, readyState '+v.readyState+' audio '+audio.state)),duration*1500+25000)
    })
    v.playbackRate=1
    const start=performance.now()
    await v.play()
    await done
    const elapsed=(performance.now()-start)/1000
    const q=v.getVideoPlaybackQuality()
    await audio.close()
    window.readSheet=i=>sheets[i].toDataURL('image/jpeg',.94).split(',')[1]
    return {duration,elapsed,rate:v.playbackRate,total:q.totalVideoFrames,dropped:q.droppedVideoFrames,
      callbacks:count,callback_gaps_over_100ms:gaps,sample_times:times,detail_times:detail,sheets:sheets.length,
      audio_peak_samples:levels,nonzero_samples:levels.filter(([,p])=>p>.001).length}
  })
  mkdirSync(out)
  for(let i=0;i<stats.sheets;i++){
    const image=await page.evaluate(i=>window.readSheet(i),i)
    writeFileSync(join(out,i?'pass-'+String(i).padStart(2,'0')+'.jpg':'playback.jpg'),Buffer.from(image,'base64'))
  }
  writeFileSync(join(out,'playback.json'),JSON.stringify(stats,null,2))
  const {sample_times,detail_times,audio_peak_samples,callback_gaps_over_100ms,...summary}=stats
  console.log({...summary,callback_gaps_over_100ms:callback_gaps_over_100ms.length})
  if(!stats.callbacks||stats.rate!==1||Math.abs(stats.elapsed-stats.duration)>Math.max(.4,stats.duration*.05))process.exitCode=1
} finally {server.close();server.closeAllConnections();await browser.close()}
