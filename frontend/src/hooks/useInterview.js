import {useEffect,useRef,useState} from 'react'
import {useNavigate,useLocation} from 'react-router-dom'
import {useInterviewContext,InterviewState as Phase} from '../context/interview/InterviewContext'
import {speak,stopSpeaking} from '../utils/speech'
import {startRecording,stopRecording,releaseRecorder} from '../utils/recorder'
import {startTimer,stopTimer} from '../utils/timer'
import {uploadInterviewAudio} from '../services/interview/interviewService'
import {generateFinalReport} from '../services/interview/reportService'
import toast from 'react-hot-toast'

export default function useInterview(role){
 const navigate=useNavigate()
 const {state}=useLocation()
 const questions=state?.questions||[]
 const ctx=useInterviewContext()
 const latest=useRef(ctx)
 latest.current=ctx
 const [index,setIndex]=useState(0)
 const [phase,setPhase]=useState(Phase.AI_SPEAKING)
 const [time,setTime]=useState(90)
 const [attempt,repeat]=useState(0)
 const [draft,setDraft]=useState('')
 const [code,setCode]=useState('')
 const [language,setLanguage]=useState('Python')
 const [problem,setProblem]=useState('')
 const [typed,setTyped]=useState(false)
 const busy=useRef(false),recording=useRef(false),run=useRef(0)
 const timings=useRef([])
 const preview=useRef(''),previewPending=useRef(false)
 const key=useRef(crypto.randomUUID()),answers=useRef([]),snippets=useRef([])
 const question=questions[index]
 useEffect(()=>{
   ctx.setBehaviorSummary(null);ctx.setBehaviorPrediction(null)
   ctx.setFinalReport(null);ctx.setTranscripts([])
   return ()=>{releaseRecorder();stopSpeaking();stopTimer()}
 },[])
 useEffect(()=>{
   if(!question)return
   const id=++run.current
   let started=false
   busy.current=false
   timings.current[index]=null
   preview.current=''
   setDraft('');setProblem('');setTyped(false)
   setPhase(Phase.AI_SPEAKING)
   setTime(90)
   const begin=async()=>{
     if(started||id!==run.current)return
     started=true
     stopSpeaking()
     try{
       await startRecording(async audioBlob=>{
         if(!recording.current||busy.current||previewPending.current||id!==run.current)return
         previewPending.current=true
         try{
           const {transcript}=await uploadInterviewAudio({audioBlob,preview:true})
           if(recording.current&&!busy.current&&id===run.current){
             preview.current=transcript;setDraft(transcript)
           }
         }catch{/* A partial WebM may be incomplete. Always transcribe the final recording. */}
         finally{previewPending.current=false}
       })
       if(id!==run.current){releaseRecorder();return}
       recording.current=true
       ctx.setMicrophoneReady(true)
       setPhase(Phase.ANSWERING)
       startTimer(90,setTime,()=>finish(id))
     }catch{
       if(id!==run.current)return
       ctx.setMicrophoneReady(false)
       setProblem('Microphone unavailable. Type your answer or add code.')
       setTyped(true);setPhase('REVIEW')
     }
   }
   if(state.textOnly){setTyped(true);setPhase("REVIEW");return ()=>{run.current++}}
   const fallback=setTimeout(begin,Math.max(4500,question.split(/\s+/).length*550))
   speak(question,{onEnd:begin,onError:begin})
   return ()=>{run.current++;clearTimeout(fallback);stopTimer();stopSpeaking()}
 },[index,attempt])
 async function finish(id,skip=false){
   if(busy.current||id!==run.current||!recording.current)return
   busy.current=true;recording.current=false
   stopTimer()
   setPhase(Phase.SAVING)
   try{
     const audioBlob=await stopRecording()
     releaseRecorder()
     if(skip){setTyped(true);setDraft(preview.current)}
     else{
       const result=await uploadInterviewAudio({audioBlob})
       if(id===run.current){timings.current[index]=result.timing??null;setDraft(result.transcript)}
     }
   }catch(e){
     if(id!==run.current)return
     releaseRecorder()
     setProblem(e.response?.data?.detail||'Transcription failed. Correct the text below or record again.')
   }finally{
     if(id===run.current){busy.current=false;setPhase('REVIEW')}
   }
 }
 async function confirm(){
   if(phase!=='REVIEW'||busy.current)return
   if(!draft.trim()&&!code.trim()){toast.error('Enter an answer or code first.');return}
   busy.current=true
   const id=run.current
   answers.current[index]=draft.trim()
   snippets.current[index]={language,code}
   ctx.setTranscripts(answers.current.map((transcript,i)=>({question:questions[i],transcript,...snippets.current[i]})))
   if(index+1<questions.length){setCode('');setLanguage("Python");setIndex(index+1);return}
   setPhase(Phase.PROCESSING)
   const payload={role,questions,timings:timings.current.slice(0,questions.length),answers:[...answers.current],snippets:[...snippets.current],key:key.current,cloud:!!state.cloud,metrics:latest.current.behaviorSummary,eye:latest.current.behaviorSummary?.eyeContact??null}
   try{
     const report=await generateFinalReport(payload)
     if(id!==run.current)return
     ctx.setBehaviorPrediction(report.behaviorPrediction)
     ctx.setFinalReport(report)
     navigate('/report?id='+report.id,{replace:true})
   }catch(e){
     if(id!==run.current)return
     busy.current=false;setPhase('REVIEW')
     setProblem(e.response?.data?.detail||'Report could not be saved. Your answers are still here. Retry submission.')
   }
 }
 async function replayQuestion(){
   if(busy.current||![Phase.ANSWERING,'REVIEW'].includes(phase))return
   if(phase==='REVIEW'&&draft.trim()&&!window.confirm('Replace the transcript with a new take? Your code will stay.'))return
   busy.current=true;stopTimer()
   if(recording.current){recording.current=false;try{await stopRecording()}catch{}}
   releaseRecorder();repeat(n=>n+1)
 }
 const editor={draft,setDraft,code,setCode,language,setLanguage,problem,typed,confirm,skip:()=>finish(run.current,true),last:index===questions.length-1,review:phase==='REVIEW',saving:phase===Phase.SAVING}
 return {editor,currentQuestion:question,currentIndex:index,totalQuestions:questions.length,interviewState:phase,isSpeaking:phase===Phase.AI_SPEAKING,isRecording:phase===Phase.ANSWERING,isSubmitting:[Phase.SAVING,Phase.PROCESSING].includes(phase),timeLeft:time,replayQuestion,finishAnswer:()=>finish(run.current)}
}
