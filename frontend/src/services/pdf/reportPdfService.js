import jsPDF from 'jspdf'
import autoTable from 'jspdf-autotable'
export function downloadInterviewReport(report){
 const doc=new jsPDF()
 doc.setFontSize(22);doc.text('AIHire',14,20)
 doc.setFontSize(16);doc.text('Interview Performance Report',14,30)
 const scores=[['Overall Score',report.overallScore],['Technical Score',report.technicalScore],['Communication Score',report.communicationScore],['Interview Presence',report.interviewPresence],['Resume Alignment',report.resumeAlignment]]
 autoTable(doc,{startY:40,head:[['Metric','Score']],body:scores.map(([name,value])=>[name,value??'Unavailable'])})
 let y=doc.lastAutoTable.finalY+12
 function block(title,lines){
  if(y>260){doc.addPage();y=18}
  doc.setFontSize(15);doc.text(title,14,y);y+=8
  doc.setFontSize(11)
  for(const line of lines.filter(Boolean)){
   for(const row of doc.splitTextToSize(line,178)){
    if(y>280){doc.addPage();y=18}
    doc.text(row,14,y);y+=6
   }
   y+=2
  }
  y+=5
 }
 const audio=report.audioSummary,camera=report.behaviorSummary,pred=report.behaviorPrediction
 if(audio||camera||pred)block("Behavior Insights",[
   audio?"Speaking activity "+audio.percent+"% of recorded answer time":"No audio timing available",
   camera?.steadyPercentage!=null?"Head stability "+camera.steadyPercentage+"%":null,
   camera?"Facing camera "+camera.eyeContact+"% | Blinks "+camera.blinkCount+" | Smile signal "+camera.smilePercentage+"%":null,
   pred?"Experimental estimates only. "+Object.entries(pred).map(([k,v])=>k+" "+(report.researchModel?["very low","low","high","very high"]:["low","moderate","high","very high"])[v]).join(", "):"No classifier predictions saved"
 ])
 block("Strengths",report.strengths||[])
 block("Areas for Improvement",report.improvements||[])
 block("Summary",[report.summary])
 block("Interview Readiness",[report.interviewReadiness])
 report.feedback?.forEach((tip,i)=>block("Question "+(i+1),[report.questions[i],report.answers[i]||"Code only",report.snippets?.[i]?.code ? report.snippets[i].language+"\n"+report.snippets[i].code : "",tip]))
 doc.save("AIHire_Report.pdf")
}
