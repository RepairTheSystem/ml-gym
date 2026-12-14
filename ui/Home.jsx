import React, {useEffect,useState} from 'react'
import {ArrowRight, CalendarDays, Layers, Clock3, AudioLines, BrainCircuit, ChevronRight, Check, Code2, ChartNoAxesCombined, CalendarCheck2, Compass, BookOpen, PenLine} from 'lucide-react'
import {api, Badge, modes, tracks, extra, dueText, dateLabel} from './shared'

// Проекция сетки с двумя пиками. Плотность точек уменьшается к краям.
function Landscape(){
  const project=(x,y)=>{
    const z=Math.exp(-((x-0.32)**2*4+(y+0.15)**2*3.5)) + .55*Math.exp(-((x+.63)**2*7+(y-.1)**2*4))
    return [270+180*x-98*y,184+24*x+73*y-155*z+8*Math.cos(4*x-3*y)]
  }
  const lines=Array.from({length:35},(_,j)=>Array.from({length:59},(_,i)=>project(i/24-1.2,j/17-1)))
  return <svg className="landscape" aria-hidden="true" viewBox="0 0 540 300">
    <defs><linearGradient id="surface" x1="0" y1="1" x2="1" y2="0"><stop stopColor="#58a594"/><stop offset=".83" stopColor="#cbff94"/></linearGradient></defs>
    {lines[0].map((_,i)=><polyline key={i} fill="none" stroke="#6cd2b0" strokeOpacity=".16" points={lines.map(row=>row[i]).join(' ')}/>)}
    {lines.map((row,i)=><g key={i}>
      <polyline points={row.join(' ')} fill="none" stroke="url(#surface)" strokeWidth=".9" opacity={.43+i*.012}/>
      {row.map(([x,y],j)=>(i%2===0&&j%2===0)&&<circle key={j} cx={x} cy={y} r={i%4===0&&j%4===0?1.6:.9} fill="#c9ffa6"/>)}
    </g>)}
  </svg>
}

export function Home({data,start,go,busy,ai}){
  const {session:s,stats}=data
  const [track,setTrack]=useState('')
  const [minutes,setMinutes]=useState(35)
  const [interview,setInterview]=useState(false)
  const startMode = mode => start({mode,track:mode==='practice'?track:'',minutes,ai})
  const due=data.skills.filter(v=>v.due_in!==null&&v.due_in<=0&&!v.skill.startsWith('nlp.'))
  const statsRows = [
    ['Самостоятельно',stats.solo+' из '+stats.total],
    ['К повторению',String(stats.due)],
    ['Новые задачи на интервью',stats.controls?stats.controls_passed+' из '+stats.controls:'—']
  ]
  return <main className="wrap dashboard">
    <div className="intro"><div><div className="eyebrow">LLM / NLP</div><h1>Тренировка на сегодня</h1></div>
      <span className="date"><CalendarDays/> {new Date(data.now*1000).toLocaleDateString('ru-RU',{weekday:'long',day:'numeric',month:'long'})}</span>
    </div>
    <div className="columns">
      <div className="hero">
        <Landscape/>
        <div className="heroBody">
          <div className="overline"><span className="pulse"/>{s?'Сессия сохранена':'Ежедневная практика'}</div>
          <h2>{s?data.current.task.title:track?tracks[track]||extra[track]:'Разминка в Python'}</h2>
          {s?<p>{modes[s.mode]} · Задача {s.attempts.length} · {data.current.task.library}</p>:extra[track]?
            <p>{{sql:'Пиши запросы к таблицам SQLite. Проверь расходы на токены, сводки по темам и последние ответы в диалогах.',ml:'Проверь разбиение выборки, предобработку данных и расчёт метрик на задачах NLP.',rec:'Потренируйся отбирать кандидатов и оценивать выдачу по истории чтения.'}[track]}</p>:
            <p>{track?'Сфокусируйся на одной библиотеке. Решай задачи на разных данных и проверяй код на граничных случаях.':
            stats.total?'Сначала вернёмся к навыкам, которые пора повторить, затем попробуем новые задачи.':
            'Пиши код с чистого листа. Начнём с коротких задач на массивы, таблицы, тензоры и графики.'}</p>}
          {!s&&<div className="controls">
            <select aria-label="Библиотека" value={track} onChange={e=>setTrack(e.target.value)}>
              {Object.entries(tracks).map(([id,label])=><option key={id} value={id}>{label}</option>)}
              <optgroup label="Дополнительно">{Object.entries(extra).map(([id,label])=><option key={id} value={id}>{label}</option>)}</optgroup>
            </select>
            <select aria-label="Бюджет времени" value={minutes} onChange={e=>setMinutes(+e.target.value)}>
              {[30,35,40].map(m=><option key={m} value={m}>до {m} мин</option>)}
            </select>
          </div>}
          <button className="btn lime" disabled={!!busy} onClick={()=>s?go('work'):startMode('practice')}>
            {s?'Продолжить':busy==='start'?'Подбираем задачу…':'Начать тренировку'} <ArrowRight/>
          </button>
        </div>
      </div>
      <section className="panel today">
        <div className="row between"><h3>Последние 7 дней</h3><CalendarCheck2 className="green"/></div>
        <div className="days">
          {stats.active_days.map((on,i)=>{
            const d = new Date(data.now*1000)
            d.setDate(d.getDate()+i-6)
            return <div key={i} className={on?'on':i===6?'now':''}>
              <span>{d.toLocaleDateString('ru-RU',{weekday:'short'})}</span><b>{on?<Check size={15}/>:d.getDate()}</b>
            </div>
          })}
        </div>
        {statsRows.map(([k,v])=><div key={k} className="row between stat"><span>{k}</span><b>{v}</b></div>)}
        <button className="link" onClick={()=>go('progress')}>Карта навыков <ChevronRight/></button>
      </section>
    </div>
    {!s && <><h2 className="sectionTitle">Другие форматы</h2>
      <div className="duo">
        <section className="panel format">
          <span className="illustration lilac"><Layers/></span>
          <div><h3>Кейс недели</h3><p>Сквозная задача по NLP. Проверь поиск для RAG, сравни ответы моделей или найди похожие тексты.</p>
          <div className="row between"><span className="muted row"><Clock3/>30–35 мин{stats.case_in===0?' · Пора пройти':''}</span>
          <button className="link" disabled={!!busy} onClick={()=>startMode('case')}>Начать кейс <ArrowRight/></button></div></div>
        </section>
        <section className="panel format">
          <span className="illustration peach"><AudioLines/></span>
          <div><h3>Собеседование</h3><p>Пиши код на время без подсказок. После сессии откроются эталоны, ревью и вопросы по решениям.</p>
          <div className="row between"><span className="muted row"><Clock3/>{minutes} мин</span>
          <button className="link" onClick={()=>setInterview(true)} disabled={!!busy}>Настроить <ArrowRight/></button></div></div>
        </section>
      </div></>}
    {interview&&<div className="overlay"><section role="dialog" aria-modal="true" aria-label="Собеседование" className="panel modal">
      <h2>Собеседование</h2><p>Таймер идёт даже при закрытой вкладке. Паузы и помощь во время сессии недоступны. Когда время закончится, сохраним твой код.</p>
      <div className="row">{[30,35,40].map(m=><button className={'btn '+(minutes===m?'primary':'')} key={m} onClick={()=>setMinutes(m)}>{m} мин</button>)}</div>
      <div className="row end"><button className="btn" onClick={()=>setInterview(false)}>Отмена</button><button className="btn primary" disabled={!!busy} onClick={()=>startMode('interview')}>Запустить таймер</button></div>
    </section></div>}
    {due.length>0&&<section className="due"><h2 className="sectionTitle">Пора повторить</h2>
      <div className="row">{due.map(d=><span className="tag" key={d.skill}>{d.library} · {d.label}</span>)}</div>
    </section>}
    <div className="footnote"><Code2/> Заданий в банке — {data.task_count}. {data.codespace?'Код и прогресс хранятся в твоём GitHub Codespace. Оставь порт приватным.':'Python работает на этом компьютере.'} Запускай только свой код.</div>
  </main>
}

export function Progress({data}){
  const [filter,set]=useState('')
  const [map,setMap]=useState([])
  const [subject,setSubject]=useState('nlp')
  const subjects={nlp:'LLM / NLP',np:'NumPy',pd:'pandas',torch:'PyTorch',plt:'Matplotlib',sns:'Seaborn',sql:'SQL',ml:'ML',rec:'RecSys'}
  useEffect(()=>{api('map').then(setMap).catch(()=>setMap([]))},[])
  const items = data.skills.filter(v=>v.skill.startsWith(filter))
  const {stats:s}=data
  return <main className="wrap narrow">
    <div className="eyebrow">Прогресс</div><h1>Карта навыков</h1>
    <p className="desc">Самостоятельное решение засчитывается после всех проверок без подсказок и помощи GPT. Повторная отправка того же кода не добавляет попытку.</p>
    <div className="metrics">
      <div><PenLine/><strong>{s.solo} / {s.total}</strong><span>Самостоятельно</span></div>
      <div><ChartNoAxesCombined/><strong>{s.controls_passed} / {s.controls}</strong><span>Новые задачи на интервью</span></div>
      <div><Compass/><strong>{s.due}</strong><span>Пора повторить</span></div>
    </div>
    <div className="row filters">{Object.entries({...tracks,'':'Все навыки',nlp:'LLM / NLP',...extra}).map(([k,name])=><button key={k} aria-pressed={k===filter} onClick={()=>set(k)}>{name}</button>)}</div>
    <section className="panel skillList">
      <div className="skill head"><span>Навык</span><span>Сам / всего</span><span>С помощью¹</span><span>Повтор</span></div>
      {items.map(s=><div className="skill" key={s.skill}>
        <div><small>{s.library}</small><b>{s.label}</b></div>
        <div><b>{s.solo} / {s.total}</b><div className="bar"><i style={{width:(s.solo/Math.max(s.total,1)*100)+'%'}}/></div></div>
        <span>{s.assisted}</span><span className={s.due_in!==null&&s.due_in<=0?'green':''}>{dueText(s)}</span>
      </div>)}
    </section>
    <p className="desc">¹ Включая открытие эталона. В число попыток входят пропуски и истечение времени. Без оценки осталось {s.unfinished}. На интервью отдельно считаются только впервые встреченные задачи.</p>
    {!!map.length&&<section className="plan">
      <h2 className="sectionTitle">Что осваивать дальше</h2>
      <p className="desc">В карте {map.length} навыка, по {data.skills.length} уже есть задачи. Остальные темы включены в план.</p>
      <div className="row filters">{Object.entries(subjects).map(([k,name])=><button key={k} aria-pressed={k===subject} onClick={()=>setSubject(k)}>{name}</button>)}</div>
      <div className="panel skillList">{map.filter(item=>item.skill.startsWith(subject+'.')).map(item=>
        <details key={item.skill}><summary>{item.goal}</summary>
          <div className="row"><code>{item.skill}</code><span className="tag">{item.active?'Есть практика':'В плане'}</span></div>
          <p>Опорные навыки — {item.base}</p><p>Для повторения — {item.example}</p>
        </details>)}</div>
    </section>}
  </main>
}

export function History({data,open,go}){
  return <main className="wrap narrow">
    <div className="eyebrow">Журнал</div><h1>История занятий</h1>
    {!data.sessions.length?<section className="panel placeholder"><BookOpen/><h3>Здесь будут решения и разборы</h3>
      <button className="btn primary" onClick={()=>go('home')}>К тренировке <ArrowRight/></button></section>:
      data.sessions.map(s=><section key={s.id} className="panel journal">
        <div className="row between"><h3>{modes[s.mode]} · {dateLabel(s.started)}</h3><span className="muted">{s.attempts.filter(a=>a.outcome==='solo').length} из {s.attempts.length} самостоятельно</span></div>
        {s.attempts.map(a=><button className="entry" key={a.id} onClick={()=>open(a.id)}>
          <span><small>{a.skill} · Проверок {a.checks}</small><b>{a.title}</b></span><Badge value={a.outcome}/><ChevronRight/></button>)}
      </section>)}
  </main>
}
