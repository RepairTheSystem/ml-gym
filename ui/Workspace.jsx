import React,{useState,useEffect,useRef} from 'react'
import {ArrowLeft,ArrowRight,Clock3,Play,Send,Terminal,Lightbulb,CheckCircle2,Braces,MessageCircle,CornerDownRight,TriangleAlert,RotateCcw,ChevronsRight,BookOpen,ChevronDown,SquareCode,FileCode2,ScanEye,Sparkles} from 'lucide-react'
import Editor from './Editor'
import {Badge,api,modes} from './shared'

const modKey=/Mac|iPhone|iPad/.test(navigator.platform)?'⌘':'Ctrl'

function Timer({deadline,serverTime,refresh}){
  const [left,set]=useState(deadline-serverTime)
  useEffect(()=>{
    const end=Date.now()+(deadline-serverTime)*1000
    const id=setInterval(()=>{
      const sec=Math.ceil((end-Date.now())/1000)
      set(Math.max(0,sec))
      if(sec<=0){clearInterval(id);refresh()}
    },500)
    return ()=>clearInterval(id)
  },[deadline,serverTime])
  return <span className={'row timer '+(left<180?'red':'')}><Clock3/>{Math.floor(left/60)}:{String(left%60).padStart(2,'0')}</span>
}

function Output({result:r,busy,stale,sql}){
  const waiting=busy==='run'||busy==='check'
  return <section className="panel output" aria-live="polite">
    <div className="row between"><h3 className="row"><Terminal/>Результат</h3>
      {!!r.total && <span className="muted">{r.passed} из {r.total} проверок</span>}</div>
    {waiting ? <p className="row"><i className="spinner"/>{sql?'SQLite выполняет запрос…':'Python выполняет код…'}</p>:
      !r.status?(sql?<p className="muted">Запусти запрос, чтобы увидеть результат на открытом примере.</p>:<p className="muted">Здесь появятся вывод, таблицы и графики. Для просмотра данных используй <code>display()</code> или <code>print()</code>.</p>):
      <><p className={'result '+r.status}>{stale?'Код изменён. Запусти заново.':r.message}</p>
        {r.stdout&&<pre>{r.stdout}</pre>}
        {r.outputs?.map((v,i)=>v.kind==='image'?<img alt="График из решения" key={i} src={'data:image/png;base64,'+v.data}/>:
          v.kind==='table'?<div className="tableWrap" key={i}><table><thead><tr>{v.columns.map((c,j)=><th key={j}>{c}</th>)}</tr></thead>
            <tbody>{v.rows.map((row,k)=><tr key={k}>{row.map((cell,j)=><td key={j}>{cell}</td>)}</tr>)}</tbody></table></div>:<pre key={i}>{v.text}</pre>)}</>}
  </section>
}

function Mentor({a,send,busy,open,ai}){
  const [question,setQ]=useState('')
  const call=async()=>{if(await send('followup',{question})) setQ('')}
  return <section className="panel mentor">
    <div className="row between"><h3 className="row"><Sparkles/>Наставник</h3>
      <small>{ai?'Codex':'Локально'}</small></div>
    {a.messages.map(m=><div className="note" key={m.id}>
      {m.question&&<p className="question">{m.question}</p>}
      <small>{{hint:'Подсказка',review:'Ревью',followup:'Диалог'}[m.kind]} · {m.source==='codex'?'Codex':'Локально'}</small>
      <p>{m.text}</p></div>)}
    {open&&<button className="btn hint" onClick={()=>send('hint')} disabled={!!busy||a.hints>=3}>
      <Lightbulb/>{['Дай направление','Подскажи метод','Покажи похожий пример','Все подсказки открыты'][a.hints]} <span>{a.hints}/3</span></button>}
    {ai&&<>
      <div className="row">
        <button className="btn thin" disabled={!!busy} onClick={()=>send('review')}><ScanEye/>Ревью кода</button>
        <button className="btn thin" disabled={!!busy} onClick={()=>send('followup')}><MessageCircle/>Спроси меня</button>
      </div>
      <form className="ask" onSubmit={e=>{e.preventDefault();call()}}>
        <input aria-label="Вопрос наставнику" value={question} maxLength={1000} onChange={e=>setQ(e.target.value)} placeholder="Задать вопрос по коду…"/>
        <button className="icon" aria-label="Отправить вопрос" disabled={!!busy||!question.trim()}><Send/></button>
      </form>
    </>}
    {open&&<p className="fine">Подсказки и помощь GPT до сдачи отмечаются в прогрессе. {ai?'В Codex уйдут условие, текущий код и краткая история.':'Подсказки из банка доступны без сети.'}</p>}
  </section>
}

export default function Workspace({data,archive,act,go,busy,ai,refresh,error}){
  const a=archive||data.current, task=a.task, s=archive?null:data.session
  const sql=task.language==='sql'
  const open=!archive&&a.outcome==='open', interview=s?.mode==='interview'
  const [code,setCode]=useState(a.code), [saved,setSaved]=useState(true),[confirm,setConfirm]=useState('')
  const lastSaved=useRef(a.code)
  const timer=useRef(null)
  const saveInFlight=useRef(Promise.resolve())
  const currentCode=useRef(a.code)
  const saving = (newCode)=>{
    clearTimeout(timer.current)
    if(!open)return
    saveInFlight.current=saveInFlight.current.then(()=>api('do',{action:'save',attempt:a.id,code:newCode}))
      .then(()=>{lastSaved.current=newCode;setSaved(currentCode.current===newCode)}).catch(()=>{setSaved(false);error('Не удалось сохранить черновик. Проверь подключение.')})
  }
  function change(v){
    currentCode.current=v
    setCode(v);setSaved(false)
    clearTimeout(timer.current)
    timer.current=setTimeout(()=>saving(v),550)
  }
  useEffect(()=>()=>{
    clearTimeout(timer.current)
  },[])
  useEffect(()=>{
    const flush=()=>{
      if(open && code!==lastSaved.current) fetch('/api/do',{method:'POST',keepalive:true,
        headers:{'Content-Type':'application/json','X-ML-Gym':'1'},body:JSON.stringify({action:'save',attempt:a.id,code})}).catch(()=>{})
    }
    window.addEventListener('pagehide',flush)
    return ()=>window.removeEventListener('pagehide',flush)
  },[code,open])
  const send=async(action,fields={})=>{
    if(busy)return
    clearTimeout(timer.current)
    await saveInFlight.current
    const ok=await act({action,code,attempt:a.id,ai,...fields},archive?.id)
    if(ok){lastSaved.current=code;setSaved(true);setConfirm('')}
    return ok
  }
  const leave=async()=>{
    saving(code)
    await saveInFlight.current
    go(archive?'history':'home')
  }
  const dialogs={
    finish:['Завершить занятие?',interview?'Открытая задача будет засчитана как пропуск.':'Сохраним текущий код в журнале. Открытая задача останется без оценки.','Завершить'],
    skip:['Пропустить задачу?','Сохраним код и предложим повторить навык позже.','Пропустить'],
    show:['Показать решение?','Попытка завершится с пометкой «Открыт эталон».','Открыть эталон'],
    reset:['Вернуть шаблон?','Изменения в текущем редакторе будут потеряны.','Вернуть шаблон']
  }
  return <main className="wrap work">
    <div className="row between topbar">
      <div className="row">
        <button className="icon" disabled={!!busy} aria-label={archive?'К истории':'К тренировкам'} onClick={leave}><ArrowLeft/></button>
        <b>{archive?'Разбор решения':modes[s.mode]}</b>
        {s&&<><span className="muted">·</span><span>Задача {s.attempts.length}</span></>}
      </div>
      {s&&<div className="row">
        {interview?<Timer deadline={s.deadline} serverTime={data.now} refresh={refresh}/>:<span className="muted row"><Clock3/>План до {s.minutes} мин</span>}
        <button className="btn thin" disabled={!!busy} onClick={()=>open?setConfirm('finish'):send('finish')}>Завершить</button></div>}
    </div>
    <div className="bench">
      <aside className="side">
        <section className="panel brief">
          <div className="row between"><span className="tag">{task.library}</span><span className="muted">{['','База','Практика','Продвинутый'][task.level]} · {task.minutes} мин</span></div>
          <h2>{task.title}</h2>
          <p className="prompt">{task.prompt}</p>
          <div className="inputs">
            <span className="row"><Braces/>Входные данные</span>
            <code>{task.signature}</code>
            {sql?<p>Таблицы уже загружены. Напиши один запрос с SELECT или WITH.</p>:<p>Аргументы уже доступны в редакторе. Функция вызывается автоматически. {task.plot?'Верни объект Figure.':''}</p>}
            {task.sample&&<details><summary>Открытый пример</summary><pre>{task.sample}</pre></details>}
          </div>
          {!interview&&<p className="why"><CornerDownRight size={15}/> {a.source==='codex'?'Codex · ':''}{a.reason}</p>}
        </section>
        {!interview&&(open||ai||a.messages.length>0)&&<Mentor a={a} open={open} busy={busy} ai={ai} send={send}/>}
        {open&&<div className="row between">
          {!interview&&<button className="link muted" disabled={!!busy} onClick={()=>setConfirm('show')}><BookOpen/>Эталон</button>}
          <button className="link muted" disabled={!!busy} onClick={()=>setConfirm('skip')}>Пропустить <ChevronsRight/></button>
        </div>}
      </aside>
      <div className="coding">
        <section className="editor">
          <div className="row between editorHead">
            <span className="row"><FileCode2/> {sql?'query.sql':'solution.py'}</span>
            {open?<span className="row">{saved?'Сохранено':'Сохраняем…'}
              <button className="icon" aria-label="Вернуть шаблон" title="Вернуть шаблон" disabled={!!busy} onClick={()=>setConfirm('reset')}><RotateCcw/></button></span>
              :<span>Только чтение</span>}
          </div>
          <Editor key={a.id} value={code} language={task.language} readOnly={!open||!!busy} onChange={change}
            onRun={()=>send('run')} onCheck={()=>send('check')}/>
          <div className="row between editorFoot">
            {open?<><button className="btn" onClick={()=>send('run')} disabled={!!busy}><Play/>Запустить <kbd>{modKey} ↵</kbd></button>
              <button className="btn primary" onClick={()=>send('check')} disabled={!!busy}><CheckCircle2/>Проверить <kbd>{modKey} ⇧ ↵</kbd></button></>:
              <><Badge value={a.outcome}/>{s&&<button className="btn primary" disabled={!!busy} onClick={()=>send(s.has_next?'next':'finish')}>{s.has_next?'Дальше':'К итогам'}<ArrowRight/></button>}</>}
          </div>
        </section>
        <Output result={a.result} busy={busy} stale={code!==a.code} sql={sql}/>
        {task.solution&&<details className="panel reference" open={a.outcome==='shown'}><summary><SquareCode/>Вариант решения</summary><pre>{task.solution}</pre></details>}
      </div>
    </div>
    {confirm&&<div className="overlay"><section className="panel modal" role="dialog" aria-modal="true" aria-label={dialogs[confirm][0]}>
      <h2>{dialogs[confirm][0]}</h2><p>{dialogs[confirm][1]}</p>
      <div className="row end"><button className="btn" onClick={()=>setConfirm('')}>Отмена</button>
        <button className="btn primary" disabled={!!busy} onClick={()=>{if(confirm==='reset'){change(task.placeholder);setConfirm('')}else send(confirm)}}>{dialogs[confirm][2]}</button></div>
    </section></div>}
  </main>
}
