// Проверка рабочего сценария приложения. Отдельная БД, без обращений к Codex.
const {chromium} = require('playwright-core')
const assert = require('node:assert/strict')
const {spawn,execFileSync} = require('node:child_process')
const fs=require('node:fs'),path=require('node:path'),net=require('node:net')
const root=path.resolve(__dirname,'..')
const bundle=process.env.GYM_BUNDLE_ROOT && path.resolve(process.env.GYM_BUNDLE_ROOT)
const mac=process.platform==='darwin'
const mod=mac?'Meta':'Control' // CodeMirror's Mod-Enter and Mod-Shift-Enter
const artifacts=path.join(root,'test-artifacts')
fs.mkdirSync(artifacts,{recursive:true})
const db=path.join(artifacts,'test-'+Date.now()+'.sqlite')
const env={...process.env, ML_GYM_DB:db,ML_GYM_OFFLINE:'1',PYTHONIOENCODING:'utf-8'}
async function freePort(requested=0){
  const server=net.createServer()
  await new Promise((resolve,reject)=>server.once('error',reject).listen(requested,'127.0.0.1',resolve))
  const port=server.address().port
  await new Promise(r=>server.close(r))
  return port
}
async function main(){
  const port=await freePort(bundle?8775:0),url='http://127.0.0.1:'+port
  const runtime=mac?'runtime/bin/python3':'runtime/python.exe'
  const portable=bundle && (mac || fs.existsSync(path.join(bundle,runtime)))
  const python=bundle?path.join(bundle,portable?runtime:'.venv/Scripts/python.exe'):'python'
  const args=bundle?['-I','-B','-X','utf8','launch.py','--no-browser',...(portable?[]:['--inside-venv'])]:
    ['start.py','--no-browser','--offline','--port',String(port)]
  const profile=bundle && fs.mkdtempSync(path.join(artifacts,'profile-'))
  const childEnv=!bundle?env:mac?
    {HOME:profile,PATH:'/usr/bin:/bin:/usr/sbin:/sbin',ML_GYM_OFFLINE:'1',PYTHONIOENCODING:'utf-8'}:
    {...env,LOCALAPPDATA:profile,PATH:process.env.SystemRoot+'\\System32;'+process.env.SystemRoot,PYTHONPATH:''}
  const ref=id=>execFileSync(python,[
    '-I','-B','-X','utf8','-c',
    'import sys;sys.path.insert(0,".");from gymapp.planner import TASKS;t=TASKS[sys.argv[1]];print(t.get("sql",t["solution"]))',id
  ],{cwd:bundle||root,env:childEnv,encoding:'utf-8'})
  const service=spawn(python,args,{cwd:bundle||root,env:childEnv,stdio:'inherit',windowsHide:true})
  let browser,page
  const errors=[]
  try{
    for(let i=0;i<100;i++){
      if(service.exitCode!==null)throw new Error('ML Gym exited early: '+service.exitCode)
      if(await fetch(url).then(r=>r.ok).catch(()=>false))break
      await new Promise(r=>setTimeout(r,180))
    }
    browser=await chromium.launch({channel:process.env.GYM_BROWSER||'chrome',headless:true})
    page=await browser.newPage({viewport:{width:1440,height:950},locale:'ru-RU'})
    page.setDefaultTimeout(35000)
    page.on('pageerror',e=>{console.log(e);errors.push(e.message)})
    const shot=async name=>{await page.screenshot({path:path.join(artifacts,name+'.png'),fullPage:true})}
    const state=()=>fetch(url+'/api/state',{headers:{'X-ML-Gym':'1'}}).then(r=>r.json())
    const click=name=>page.getByRole('button',{name,exact:true}).click()
    const ready=()=>page.locator('.cm-content').waitFor()
    const write=async code=>{
      await ready()
      await page.locator('.cm-content').click()
      await page.keyboard.press(mod+'+a')
      await page.keyboard.insertText(code)
    }
    const check=async()=>{
      await page.locator('.editorFoot .primary').click()
      await page.locator('.output .passed').waitFor()
    }
    const fit=async()=>{
      const [w,v]=await page.evaluate(()=>[document.documentElement.scrollWidth,innerWidth])
      assert(w<=v+1,'horizontal overflow '+w+' at '+v)
    }
    await page.goto(url)
    await page.locator('.dashboard').waitFor()
    if(bundle){
      const base=mac?path.join(profile,'Library','Application Support'):profile
      assert(fs.existsSync(path.join(base,'MLGym','gym.sqlite3')))
      const first=await state()
      assert.equal(first.available,false)
      assert.equal(first.stats.solo,0)
    }
    await fit();await shot('home')
    await page.setViewportSize({width:375,height:812});await fit();await shot('phone')
    await page.setViewportSize({width:1366,height:850})
    await click('Начать тренировку'); await ready()
    let a=(await state()).current
    assert.equal(a.task_id,'np-item-scores')
    await write('def solve(scores):\n    return scores.mean(axis=1)')
    await page.keyboard.press(mod+'+Shift+Enter')
    await page.locator('.output .failed').waitFor()
    await shot('wrong')
    await page.locator('button.hint').click()
    await page.locator('.mentor .note').waitFor()
    await write(ref(a.task_id))
    await page.getByText('Сохранено',{exact:true}).waitFor()
    await click('К тренировкам')
    await click('Продолжить')
    await ready()
    assert.match(await page.locator('.cm-content').innerText(),/axis=0/)
    await page.reload();await ready()
    assert.match(await page.locator('.cm-content').innerText(),/axis=0/)
    await check()
    assert.equal((await state()).current.outcome,'assisted')
    await shot('solution')
    for(let i=1;i<5;i++){
      await click('Дальше')
      await page.locator('.editorFoot .primary').filter({hasText:'Проверить'}).waitFor()
      a=(await state()).current
      console.log('work',a.task_id)
      await write(ref(a.task_id))
      if(i===1){
        await page.keyboard.press(mod+'+Enter')
        await page.locator('.output table').waitFor()
        await shot('table')
      }
      await check()
      if(a.task.plot) {await page.locator('.output img').waitFor(); await shot('plot')}
    }
    await click('К итогам')
    await page.locator('.entry').first().waitFor()
    assert.equal((await state()).stats.solo,4)
    await page.locator('.entry').first().click()
    await page.locator('.reference').waitFor()
    await click('К истории')
    await click('Прогресс')
    await page.locator('section.skillList .skill.head').waitFor()
    await page.locator('.plan details').first().waitFor()
    await page.locator('.plan summary').first().click()
    await page.locator('.plan details[open] code').waitFor()
    await shot('progress')
    await click('Практика')
    await click('Настроить');await click('Запустить таймер')
    await ready()
    assert.equal(await page.locator('.mentor').count(),0)
    await page.setViewportSize({width:360,height:800})
    await fit();await shot('interview')
    await click('Завершить')
    await page.getByRole('dialog').getByRole('button',{name:'Завершить'}).click()
    await page.locator('.journal').first().waitFor()
    await click('Практика')
    await click('Начать кейс');await ready()
    a=(await state()).current
    assert.equal(a.task.library,'LLM / NLP')
    await fit()
    await write(ref(a.task_id));await check()
    await click('К итогам')
    await page.locator('.journal').first().waitFor()
    await fit()
    await page.setViewportSize({width:1366,height:850})
    for (const track of ['sql','ml','rec']) {
      await click('Практика')
      await page.getByLabel('Библиотека').selectOption(track)
      await click('Начать тренировку')
      await ready()
      a=(await state()).current
      assert.equal(a.task.language,track==='sql'?'sql':'python')
      console.log('extra',track,a.task_id)
      await write(ref(a.task_id)); await check()
      if(track==='sql'){
        await page.locator('.output table').waitFor()
        await page.locator('.inputs summary').click()
        await shot('sql')
      }
      await click('Завершить')
      await page.locator('.journal').first().waitFor()
    }
    assert.deepEqual(errors,[])
    console.log('PASS UI: autosave, masks, 5 tasks, history, mobile, timed interview, NLP case and optional tracks')
  }catch(e){
    if(page){
      await page.screenshot({path:path.join(artifacts,'failure.png'), fullPage:true}).catch(()=>{})
      console.log((await page.locator('body').innerText()).slice(-1600))
    }
    throw e
  }finally{
    if(browser)await browser.close()
    if(bundle && !portable && process.platform==='win32' && service.pid && service.exitCode===null){
      // The venv launcher starts a second Python process on Windows.
      execFileSync('taskkill.exe',['/PID',String(service.pid),'/T','/F'],{windowsHide:true,stdio:'ignore'})
    }else service.kill()
  }
}
main().catch(e=>{console.error(e);process.exitCode=1})
