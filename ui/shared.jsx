import React from 'react'
import {CheckCircle2, LifeBuoy, CircleDashed, Timer, CircleSlash, BookOpen} from 'lucide-react'

export const tracks = {'':'Все библиотеки',np:'NumPy',pd:'pandas',torch:'PyTorch',plt:'Matplotlib',sns:'Seaborn'}
export const extra = {sql:'SQL',ml:'Классический ML',rec:'RecSys'}
export const modes = {practice:'Практика',case:'Кейс недели',interview:'Собеседование'}
export const states = {
  solo:['Самостоятельно', CheckCircle2], assisted:['С помощью',LifeBuoy],
  shown:['Открыт эталон',BookOpen], skipped:['Пропущено',CircleSlash],
  expired:['Время вышло',Timer], abandoned:['Без оценки',CircleDashed],open:['В работе',CircleDashed]
}
export function Badge({value}){
  const [label,Icon] = states[value]
  return <span className={'badge '+value}><Icon size={14}/>{label}</span>
}
export const dateLabel = ts => new Date(ts*1000).toLocaleDateString('ru-RU',{day:'numeric',month:'short'})
export function dueText(s){
  if(s.due_in===null) return 'Нет попыток'
  if(s.due_in<=0) return 'Сегодня'
  if(s.due_in===1) return 'Завтра'
  return 'Через '+s.due_in+' дн.'
}
export async function api(path, data){
  const r = await fetch('/api/'+path,{headers:{'X-ML-Gym':'1', 'Content-Type':'application/json'},
    ...(data?{method:'POST',body:JSON.stringify(data)}:{})})
  if(!r.ok) {
    const detail = (await r.json().catch(()=>({}))).detail
    throw Error(typeof detail==='string'? detail : 'Не удалось выполнить запрос. Проверь сервер ML Gym.')
  }
  return await r.json()
}
