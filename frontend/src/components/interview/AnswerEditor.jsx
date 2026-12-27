import {useState} from "react"
import {Code2} from "lucide-react"
export default function AnswerEditor({editor:e,question}){
 const [show,toggle]=useState(/\b(code|snippet|implement|query|sql|program|function|algorithm|pseudocode)\b/i.test(question))
 return <div className="mt-4 space-y-3">
  <div className="flex flex-wrap items-center justify-between gap-2">
   <h3 className="font-semibold text-slate-800">{e.review?'Review your answer':'Speech transcript'}</h3>
   {!e.review&&!e.saving&&<button onClick={e.skip} className="text-sm text-indigo-700">Switch to text or code</button>}
  </div>
  {e.problem&&<p role="alert" className="text-sm text-amber-800">{e.problem}</p>}
  {e.review?<label className="block text-sm text-slate-600">
   {e.typed?'Typed answer':'Transcript · Correct any mistakes before submitting'}
   <textarea value={e.draft} maxLength={3000} rows={3} onChange={ev=>e.setDraft(ev.target.value)}
     placeholder="Write your answer here or submit just your code." className="mt-1 block w-full rounded-xl border border-indigo-200 bg-white p-3 text-base text-slate-900 focus:outline-indigo-500"/>
  </label>:<p aria-live="polite" className="whitespace-pre-wrap rounded-xl bg-slate-50 p-3 text-sm text-slate-700">{e.draft||(e.saving?'Transcribing your answer…':'Listening… A preview appears after a few seconds of speech. Finish Answer opens the editable transcript.')}</p>}
  <button type="button" aria-expanded={show} className="flex items-center gap-2 text-sm font-semibold text-violet-700" onClick={()=>toggle(!show)}>
    <Code2 size={18}/>{show?'Hide code':e.code?'Show code · included':'Add code'}
  </button>
  {show&&<div className="overflow-hidden rounded-xl bg-slate-900">
   <div className="flex items-center justify-between gap-2 p-2 text-xs text-slate-200">
    <select aria-label="Code language" value={e.language} onChange={ev=>e.setLanguage(ev.target.value)} className="rounded-lg bg-slate-700 p-2">{['Python','Java','C','C++','C#','JavaScript','TypeScript','SQL','HTML','CSS','Go','Rust','R','Pseudocode','Other'].map(x=><option key={x}>{x}</option>)}</select>
    <span>Included with answer · {e.code.length}/6000</span>
   </div>
   <textarea aria-label="Code snippet" spellCheck={false} autoCorrect="off" autoCapitalize="off" wrap="off" maxLength={6000} value={e.code} onChange={ev=>e.setCode(ev.target.value)} rows={6} placeholder="Write or paste code here…" className="block w-full bg-slate-950 p-3 font-mono text-sm text-white outline-indigo-400"/>
  </div>}
 </div>
}
