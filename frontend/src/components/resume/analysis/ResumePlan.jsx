function Tags({items,color}) {
 return <div className="mt-2 flex flex-wrap gap-2">{items.map(s=><span key={s} className={'rounded-lg px-3 py-1 text-sm font-semibold '+color}>{s}</span>)}</div>
}
export default function ResumePlan({analysis:a}){
 const p=a.plan
 if(!p)return null
 return <section className="space-y-5 rounded-3xl border border-slate-200 bg-white p-7 shadow-sm">
  <div><h2 className="text-2xl font-bold text-slate-900">What to add to your resume</h2>
  <p className="mt-1 text-slate-500">{p.basis==='job'?'Compared with skills named in the job description.':"Compared with the "+p.role+" checklist. These are suggestions, not mandatory requirements."}</p></div>
  {a.role_fallback&&<p className="rounded-xl bg-amber-50 p-4 text-amber-900">No specific skills were recognised in the job description. The skills score uses the selected role instead. Paste the full requirements for a closer comparison.</p>}
  <div className="grid gap-4 md:grid-cols-2">
   <div className="rounded-xl bg-blue-50 p-4"><h3 className="font-semibold text-blue-900">Skills already shown · {p.matched.length}</h3>
    {p.matched.length?<Tags items={p.matched} color="bg-white text-blue-800"/>:<p className="mt-2 text-sm">No overlap detected. Check that your document contains selectable text and names the tools you used.</p>}</div>
   <div className="rounded-xl bg-orange-50 p-4"><h3 className="font-semibold text-orange-900">{p.basis==='role'?'Role skills to review':'Job skills not found'} · {p.missing.length}</h3>
    {p.missing.length?<Tags items={p.missing} color="bg-white text-orange-800"/>:<p className="mt-2 text-sm">All recognised skills are mentioned. Add examples showing how you used them.</p>}</div>
  </div>
  {p.absent.length>0&&<div><h3 className="font-semibold">Sections or evidence to check</h3><Tags items={p.absent} color="bg-slate-100 text-slate-700"/></div>}
  <ol className="ml-5 list-decimal space-y-2 text-slate-700">{p.tips.map(t=><li key={t}>{t}</li>)}</ol>
  <div className="rounded-xl border-l-4 border-indigo-500 bg-indigo-50 p-4 text-indigo-950"><h3 className="font-semibold">Project bullet template</h3><p className="my-1">{p.template}</p><p className="text-sm">Replace the brackets with your own work and verified results. Only include skills you can demonstrate.</p></div>
  {p.basis==='job'&&p.role_gaps.length>0&&<details><summary className="cursor-pointer font-semibold text-blue-700">Other {p.role} skills to explore</summary><p className="mt-2 text-sm">These were not identified in the job description and do not affect this score.</p><Tags items={p.role_gaps} color="bg-slate-100 text-slate-700"/></details>}
 </section>
}
