import React,{useEffect,useState,useRef} from 'react'
import {createRoot} from 'react-dom/client'
import {Sparkles, X, TriangleAlert, Dumbbell, ChartNoAxesColumn, History as HistoryIcon, Code2, Check} from 'lucide-react'
import {api} from './shared'
import {Home,Progress,History} from './Home'
import Workspace from './Workspace'
import './style.css'

const nav=[['home','Практика',Dumbbell],['progress','Прогресс',ChartNoAxesColumn],['history','История',HistoryIcon]]
const loading={start:'Подбираем первую задачу',next:'Подбираем следующую задачу',review:'Codex читает решение',hint:'Готовим подсказку',followup:'Codex готовит ответ'}

function App(){
  const [data,update]=useState(null),[page,setPage]=useState('home'),[archive,setArchive]=useState(null)
  const [enabled,setEnabled]=useState(()=>localStorage.getItem('gym-ai')!=='off')
  const [busy,setBusy]=useState(''),[error,setError]=useState('')
  const locked=useRef(false)
  const go=p=>{setPage(p);setError('');window.scrollTo(0,0)}
  async function refresh(expired=false){
    try {
      const d=await api('state')
      update(d)
      go(expired===true&&!d.session?'history':d.session?'work':'home')
    }catch(e){setError(e.message)}
  }
  useEffect(()=>{refresh()},[])
  async function open(id){
    try{const item=await api('history/'+id);setArchive(item);go('archive')}
    catch(e){setError(e.message)}
  }
  async function act(body,archiveId=null){
    if(locked.current)return false
    locked.current=true;setBusy(body.action);setError('')
    try{
      const d=await api('do',body)
      update(d)
      if(archiveId) setArchive(await api('history/'+archiveId))
      else if(body.action!=='ai'){
        if(!d.session) go('history')
        else if(body.action==='start'||body.action==='next')go('work')
      }
      return true
    }catch(e){
      try{const d=await api('state');update(d);if(page==='work'&&!d.session)go('history')}catch{}
      setError(e.message)
      return false
    }finally{locked.current=false;setBusy('')}
  }
  if(!data)return <div className="notice">{error||'Запускаем ML Gym…'}{error&&<button className="btn" onClick={refresh}>Повторить</button>}</div>
  const editing=page==='work'&&data.current
  const ai=!!(data.available&&(data.session?data.session.ai:enabled))
  const live=data.session?.mode==='interview'
  async function toggle(){
    if(data.session&&!await act({action:'ai',ai:!ai,attempt:data.current.id}))return
    localStorage.setItem('gym-ai',ai?'off':'on');setEnabled(!ai)
  }
  return <>
    <header className="header"><div className="wrap nav">
      <div className="brand"><span><svg width="30" height="30" viewBox="0 0 32 32" aria-hidden="true">
        <path d="M5 21 11 10 18 21 25 10" stroke="currentColor" fill="none" strokeLinecap="round" strokeLinejoin="round" strokeWidth="3.6"/>
      </svg></span>ML Gym</div>
      {!editing&&page!=='archive'&&<nav>{nav.map(([name,label,Icon])=><button key={name} disabled={!!busy||live&&name==='history'} className={page===name?'active':''} onClick={()=>go(name)}><Icon/>{label}</button>)}</nav>}
      {live?<span className="tag">Без помощи</span>:
      <button className={'ai '+(ai?'active':'')} aria-pressed={ai} onClick={toggle} disabled={!!busy||!data.available}
        title={data.available?'Подбор по истории. Для помощи отправляются условие и текущий код. Нажми для переключения.':'Codex недоступен. Работают встроенные подсказки.'}>
        <Sparkles/>{ai?'Codex включён':data.codespace?'Без GPT':'Локально'}<span className="switch"><i/></span>
      </button>}
    </div></header>
    {page==='home'&&<Home data={data} busy={busy} ai={ai} start={options=>act({action:'start',...options})} go={p=>p==='work'?refresh(true):go(p)}/>}
    {page==='progress'&&<Progress data={data}/>}
    {page==='history'&&<History data={data} go={go} open={open}/>}
    {(editing||page==='archive')&&<Workspace key={editing?'live'+data.current.id:'old'+archive.id} data={data}
       act={act} go={go} busy={busy} ai={ai} refresh={()=>refresh(true)} archive={editing?null:archive} error={setError}/>}
    {error&&<div className="notice warning" role="alert"><TriangleAlert/>{error}<button className="icon" aria-label="Закрыть" onClick={()=>setError('')}><X/></button></div>}
    {loading[busy]&&<div className="notice" role="status"><i className="spinner"/>{loading[busy]}…</div>}
  </>
}
createRoot(document.getElementById('app')).render(<App/>)
