const reasons={
 missing_model:"No trained behavior model was installed for this session. For local research, see BEHAVIOR.md.",
 insufficient_windows:"Keep your face in view for at least 10 seconds to capture a complete sample.",
 missing_columns:"The model needs its original feature list.",
 incompatible_columns:"The feature list does not match the model.",
 incompatible_model:"This model has a different set of outputs.",
 missing_dependency:"A classifier dependency is missing.",
 load_error:"The trained model could not be loaded.",
 prediction_error:"The model could not process these measurements.",
 unsupported_labels:"The classifier returned unsupported labels.",
 no_face_data:"No usable face measurements were recorded."
}
const legacyLevels=["Low","Moderate","High","Very high"]
function Card({title,value,description,color}){
 return <div className="rounded-xl bg-slate-50 p-5">
  <p className="text-sm text-slate-500">{title}</p>
  <h3 className={'my-2 text-3xl font-bold '+color}>{value}</h3>
  <p className="text-sm text-slate-600">{description}</p>
 </div>
}
export default function BehaviorInsights({report}){
 const levels=report.researchModel?["Very low","Low","High","Very high"]:legacyLevels
 const c=report.behaviorSummary,a=report.audioSummary,p=report.behaviorPrediction
 if(!c&&!a&&!p)return null
 const pct=x=>x==null?'Unavailable':Number(x).toFixed(1)+'%'
 return <section className="mt-10 rounded-3xl bg-white p-8 shadow-md">
  <h2 className="mb-6 text-2xl font-bold">Behavior Insights</h2>
  <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
   {c&&<Card title="Facing the camera" value={pct(c.eyeContact)} color="text-indigo-600" description="Face samples within 10° of centre, based on head angle. This does not measure gaze."/>}
   <Card title="Speaking Activity" value={pct(a?.percent)} color="text-emerald-700" description={a?
    (a.speechMs/1000).toFixed(1)+" s of speech detected in "+(a.recordedMs/1000).toFixed(1)+" s of recorded answers. Pauses and background voices may affect this estimate."
    :"No audio timing saved. Older reports used jaw movement, which could miss speech."}/>
   {c&&<>
    <Card title="Smile Frequency" value={pct(c.smilePercentage)} color="text-amber-700" description="Share of detected face samples with a smile signal."/>
    <Card title="Blink Count" value={c.blinkCount??'Unavailable'} color="text-blue-600" description="Blink events detected while your face was visible."/>
    <Card title="Head Stability" value={pct(c.steadyPercentage)} color="text-purple-700" description={c.steadyPercentage==null?"Requires at least four measured intervals in a new interview.":"Share of roughly half-second intervals with a change of 5° or less on each axis."}/>
   </>}
   <div className="rounded-xl bg-slate-50 p-5">
    <h3 className="font-semibold text-slate-800">AI Behavior Analysis</h3>
    {p?<><dl className="my-2 space-y-1">{['engagement','boredom','confusion','frustration'].map(k=><div className="flex justify-between gap-2" key={k}><dt className="capitalize">{k}</dt><dd>{levels[p[k]]??'Unavailable'}</dd></div>)}</dl><p className="text-sm text-slate-600">{report.researchModel ? `Research estimates from ${c?.windowCount} ten-second samples.` : "Experimental model estimates."} These cannot establish how you felt.</p></>:<div className="mt-2 text-sm text-slate-600">
    {reasons[report.classifierStatus]||'No predictions were saved for this interview.'}
    <p className="mt-2">Engagement, boredom, confusion and frustration were not assessed.</p></div>}
   </div>
  </div>
 </section>
}
