import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'

const html = readFileSync(new URL('../view/kline.html', import.meta.url), 'utf8')
function extractHelpers(source:string) {
  const normalized=source.replace(/\r\n?/g,'\n')
  const start=normalized.indexOf('  let agentLabelCache =')
  const end=normalized.indexOf('  try {\n    window.klinecharts.registerOverlay',start)
  assert.ok(start>=0 && end>start,'label helper boundaries must exist')
  return normalized.slice(start,end)
}
const helpers = extractHelpers(html)
const plain = (value:any) => JSON.parse(JSON.stringify(value))
function fixture() {
  const objects = new Map<string,any>(), payload:any = {chartCommands:[]}
  let offset = 0, gutter = 0, measureCount = 0
  const chart:any = {getBarSpace:()=>8, getOverlayById:(id:string) => objects.get(id),
    convertToPixel:(points:any[], options:any) => {assert.equal(options.absolute,false); return points.map(p=>({x:p.x+offset,y:p.y}))}}
  const fn = runInNewContext(helpers + '; ({wrapAgentLabelText,placeAgentLabels,agentLabelEntry,agentDrawingLabelFigures,patternWindowLayout,crossesBox,getCache:()=>agentLabelCache})', {
    kchart:chart, ftshareWindowId:'window', lastChartPayload:payload, visibleCandles:()=>[], currentTheme:()=>"dark",
    document:{getElementById:()=>gutter ? {} : null,createElement:()=>({getContext:()=>({
      measureText:(text:string)=>{measureCount++;return {width:Array.from(text).length*11}},font:''})})},
    rightAxisGutterWidth:()=>gutter,
  })
  const add = (id:string,name='ftvAgentRectangle',label='完整观察平台',points=[{x:40,y:40},{x:120,y:100}]) => {
    const object = {id,name,points,extendData:{label,agent:true,price:30},visible:true}
    objects.set(id,object);payload.chartCommands.push({id,type:'DRAW_AGENT_RECTANGLE'});return object
  }
  const render = (id:string,width=600,height=320, interactive=false) => {
    const overlay=objects.get(id), coordinates=chart.convertToPixel(overlay.points,{absolute:false})
    return fn.agentDrawingLabelFigures(overlay,coordinates,{width,height},
      {type:'text',...(interactive ? {ignoreEvent:false} : {}),
        attrs:{x:0,y:0,text:overlay.extendData.label},styles:{size:11,color:'#ffffff',backgroundColor:'#ff7a00'}})
  }
  return {fn,objects,payload,add,render,setOffset:(x:number)=>{offset=x},setGutter:(x:number)=>{gutter=x},measureCount:()=>measureCount}
}
function textBox(figures:any[]) {
  const text=figures.filter(f=>f.type==='text')
  return {x:text[0].attrs.x,y:text[0].attrs.y,width:Math.max(...text.map(f=>Array.from(f.attrs.text).length*11))+10,
    height:text.length*15+4,text:text.map(f=>f.attrs.text).join('')}
}
const overlaps = (a:any,b:any) => a.x < b.x+b.width && a.x+a.width > b.x && a.y < b.y+b.height && a.y+a.height > b.y

test('actual label helper extraction accepts LF and Windows CRLF without capturing unrelated chart code',()=>{
  const lf=html.replace(/\r\n?/g,'\n')
  assert.equal(extractHelpers(lf),extractHelpers(lf.replace(/\n/g,'\r\n')))
  assert.doesNotMatch(extractHelpers(lf),/registerOverlay|applyNewData|fetch\(/)
})

test('coincident same-name labels separate deterministically regardless of callback order; geometry is immutable',()=>{
  const f=fixture(); f.add('B'); f.add('A')
  const before=JSON.stringify([...f.objects.values()])
  const b=textBox(f.render('B')),a=textBox(f.render('A'))
  const cached=f.fn.getCache();f.render('B');assert.equal(f.fn.getCache(),cached)
  assert.equal(overlaps(a,b),false);assert.equal(a.text,'完整观察平台');assert.equal(b.text,a.text)
  assert.deepEqual(plain(f.render('B')),plain(f.render('B')))
  assert.equal(JSON.stringify([...f.objects.values()]),before)
  const second=fixture();second.add('A');second.add('B')
  assert.deepEqual(textBox(second.render('A')),a);assert.deepEqual(textBox(second.render('B')),b)
  assert.ok(f.render('B').some((v:any)=>v.type==='line' && v.ignoreEvent))
})

test('all four AI families share placement while non-AI trend labels are excluded',()=>{
  const f=fixture()
  f.add('rectangle');f.add('trend','ftvTrendLine','趋势线')
  f.add('channel','ftvAgentChannel','平行通道',[{x:40,y:40},{x:120,y:100},{x:40,y:60},{x:120,y:120}])
  f.add('horizontal','ftvHorizontalLine','指定价位',[{x:120,y:50}])
  const boxes=['rectangle','trend','channel','horizontal'].map(id=>textBox(f.render(id)))
  for(let a=0;a<boxes.length;a++)for(let b=a+1;b<boxes.length;b++)assert.equal(overlaps(boxes[a],boxes[b]),false)
  assert.equal(boxes[3].text,'指定价位 30')
  assert.equal(f.fn.agentLabelEntry({id:'manual',name:'ftvTrendLine',extendData:{label:'手动线'}},[{x:40,y:40},{x:120,y:100}],600,320,()=>22),null)
})

test('edge clamping respects the percentage-axis gutter; long Chinese names wrap without shortening',()=>{
  const f=fixture(); f.setGutter(80)
  const name='这是用户要求完整保留的中文平台名称'.repeat(3)
  f.add('long','ftvAgentRectangle',name,[{x:310,y:2},{x:340,y:80}])
  const figures=f.render('long',400,320),box=textBox(figures)
  assert.equal(box.text,name);assert.ok(figures.filter((v:any)=>v.type==='text').length>1)
  assert.ok(box.x>=4 && box.x+box.width<=316);assert.ok(box.y>=4 && box.y+box.height<=316)
  assert.ok(figures.filter((v:any)=>v.type==='text').every((v:any)=>v.styles.color==='#ffffff'))
})

test('text annotations at adjacent prices keep their complete labels and interactive hit areas',()=>{
  const f=fixture()
  const a=f.add('gap-high','ftvAgentAnnotation','',[{x:200,y:80}])
  const b=f.add('gap-close','ftvAgentAnnotation','',[{x:200,y:85}])
  Object.assign(a.extendData,{annotationKind:'text_annotation',text:'缺口下沿'})
  Object.assign(b.extendData,{annotationKind:'text_annotation',text:'缺口 K 线收盘价'})
  const before=JSON.stringify([a.points,b.points])
  const figuresA=f.render('gap-high',420,220,true), figuresB=f.render('gap-close',420,220,true)
  const boxA=textBox(figuresA), boxB=textBox(figuresB)
  assert.equal(overlaps(boxA, boxB),false)
  assert.equal(boxA.text,'缺口下沿'); assert.equal(boxB.text,'缺口 K 线收盘价')
  assert.ok([...figuresA,...figuresB].filter((figure:any)=>figure.type==='text').every((figure:any)=>figure.ignoreEvent===false))
  assert.equal(JSON.stringify([a.points,b.points]),before)
})

test('pan/zoom projections and pane resize reflow labels without requiring a new snapshot revision',()=>{
  const f=fixture();f.add('A');f.add('B')
  const first=textBox(f.render('A')); f.setOffset(100)
  assert.equal(textBox(f.render('A')).x,first.x+100)
  const narrower=textBox(f.render('A',200,180))
  assert.ok(narrower.x+narrower.width<=196);assert.ok(narrower.y+narrower.height<=176)
})

test('fully offscreen or hidden objects do not reserve space or leave floating labels',()=>{
  const f=fixture();f.add('visible');f.add('off','ftvAgentRectangle','屏幕外',[{x:-220,y:20},{x:-120,y:120}])
  assert.equal(f.render('off').length,0)
  const before=textBox(f.render('visible'));f.objects.get('off').visible=false
  assert.deepEqual(textBox(f.render('visible')),before)
  f.add('line','ftvHorizontalLine','超范围',[{x:40,y:-20}]);assert.equal(f.render('line').length,0)
})

test('updates/deletes/restores use the current SDK objects and do not leave cached label reservations',()=>{
  const f=fixture();f.add('A');f.add('B')
  const shared=textBox(f.render('B'))
  f.objects.delete('A');f.payload.chartCommands=f.payload.chartCommands.filter((c:any)=>c.id!=='A')
  const single=textBox(f.render('B'));assert.notDeepEqual(shared,single)
  f.objects.get('B').extendData.label='新名称';assert.equal(textBox(f.render('B')).text,'新名称')
  f.objects.get('B').extendData.label='完整观察平台';f.add('A')
  assert.deepEqual(textBox(f.render('B')),shared)
})

test('layout helper is bounded and stable for dense inventory; rendering falls back if SDK APIs fail',()=>{
  const f=fixture(),entries=Array.from({length:180},(_,i)=>({id:String(i).padStart(3,'0'),x:10,y:10,width:80,height:19}))
  const first=f.fn.placeAgentLabels(entries,600,320),second=f.fn.placeAgentLabels([...entries].reverse(),600,320)
  assert.equal(first.size,180);assert.deepEqual(plain([...first]),plain([...second]))
  for(const box of first.values())assert.ok(box.x>=4 && box.y>=4 && box.x+box.width<=596 && box.y+box.height<=316)
  f.add('A');f.add('bad');f.objects.get('bad').points=null
  assert.equal(f.render('A')[0].attrs.text,'完整观察平台')
})

test('label layout cannot mutate application, observation, receipt or geometry protocols',()=>{
  assert.doesNotMatch(helpers,/createOverlay|removeOverlay|overrideOverlay|applyNewData|fetch\(|localStorage|render_verified|pixel_verified/)
  assert.match(helpers,/absolute: false/)
  assert.match(helpers,/if \(agentLabelCache.key !== key\)/)
  assert.match(helpers,/let comparisonsLeft = 30000/)
})

test('FtShare leaders stop at the label edge and keep adjacent repeated names readable',()=>{
  const f=fixture()
  const points=[{x:128,y:146},{x:154,y:146},{x:182,y:146},{x:208,y:146},{x:234,y:146}]
  const entries=points.map((p,i)=>{
    const item=f.add(String(9-i),'ftvAgentAnnotation','',[p])
    Object.assign(item.extendData,{annotationKind:'text_annotation',text:'重复名称',ftshare:true,below:true})
    return item
  })
  const boxes:any[]=[], leaders:any[]=[]
  for(const [i,entry] of entries.entries()){
    const figures=f.render(entry.id,410,310,true)
    const box=figures.find((v:any)=>v.type==='rect').attrs
    const [a,b]=figures.find((v:any)=>v.type==='line').attrs.coordinates
    assert.deepEqual(plain(a),points[i])
    assert.deepEqual(plain(b),{
      x:Math.max(box.x,Math.min(a.x,box.x+box.width)),
      y:Math.max(box.y,Math.min(a.y,box.y+box.height)),
    })
    assert.ok(a.x!==b.x || a.y!==b.y)
    assert.equal(textBox(figures).text,'重复名称')
    assert.ok(boxes.every(other=>!overlaps(other,box)))
    boxes.push(box)
    leaders.push([a,b])
  }
  for(const [i,[a,b]] of leaders.entries()) for(const [j,box] of boxes.entries()){
    if(i===j) continue
    for(let k=1;k<=100;k++){
      const x=a.x+(b.x-a.x)*k/100, y=a.y+(b.y-a.y)*k/100
      assert.ok(x<box.x||x>box.x+box.width||y<box.y||y>box.y+box.height)
    }
  }
})

test('FtShare narrow panes wrap full labels and reserve space for the last price',()=>{
  const f=fixture()
  f.setGutter(52)
  const edge=f.add('end','ftvAgentAnnotation','',[{x:333,y:212}])
  const text='观察点（包含完整文字，换行后仍应保留）'
  Object.assign(edge.extendData,{annotationKind:'text_annotation',text,ftshare:true,below:true})
  const shapes=f.render('end',390,320,true)
  const box=textBox(shapes)
  assert.equal(box.text,text)
  assert.ok(box.x+box.width<=338 && box.y+box.height<=320)
  assert.ok(shapes.filter((v:any)=>v.type==='text').length>1)
  assert.equal(shapes.find((v:any)=>v.type==='circle').attrs.x,333)
})

test('FtShare title repels wrapped labels and leaders as the visible highlight changes',()=>{
  const f=fixture()
  f.setGutter(52)
  const point=f.add('peak','ftvAgentAnnotation','',[{x:180,y:46}])
  const text='鸭头顶前高/区间最高点'
  Object.assign(point.extendData,{annotationKind:'text_annotation',text,ftshare:true})
  const draw=()=>f.render('peak',412,310,true)
  const rect=(figures:any[])=>figures.find(v=>v.type==='rect').attrs
  const unreserved=rect(draw())
  const layer={visible:true,points:[{x:50},{x:310}],extendData:{name:'老鸭头',highlight:true}}
  f.objects.set('window',layer)
  const title=()=>f.fn.patternWindowLayout(layer.extendData.name,layer.points,360).title
  assert.ok(overlaps(title(),unreserved))
  const figures=draw()
  assert.equal(overlaps(title(),rect(figures)),false)
  assert.equal(textBox(figures).text,text)
  const [anchor,tip]=figures.find((v:any)=>v.type==='line').attrs.coordinates
  assert.deepEqual(plain(anchor),point.points[0])
  assert.equal(f.fn.crossesBox(anchor,tip,title()),false)
  layer.points=[{x:340},{x:520}]
  assert.ok(title().x+title().width<=360)
  assert.deepEqual(rect(draw()),unreserved)
  layer.points=[{x:50},{x:310}]
  assert.deepEqual(rect(draw()),rect(figures))
  layer.visible=false
  assert.deepEqual(rect(draw()),unreserved)
  layer.visible=true
  layer.points=[{x:-100},{x:-20}]
  assert.deepEqual(rect(draw()),unreserved)
})

test('FtShare wrapping keeps the price and closing punctuation together without losing characters',()=>{
  const f=fixture()
  for (const text of ['价格区间（收盘13.37）','收盘位置（参考点位）']) {
    const item=f.add(text,'ftvAgentAnnotation','',[{x:180,y:140}])
    Object.assign(item.extendData,{annotationKind:'text_annotation',text,ftshare:true})
    const lines=f.render(text,530,330,true).filter((v:any)=>v.type==='text').map((v:any)=>v.attrs.text)
    assert.equal(lines.join(''),text)
    assert.ok(lines.length>1)
    assert.ok(lines.every((line:string)=>!line.startsWith('）') && !line.endsWith('（')))
    if(text.includes('13.37')) assert.ok(lines.some((line:string)=>line.includes('13.37')))
  }
})
