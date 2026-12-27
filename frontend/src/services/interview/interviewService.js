import api,{cloudPermission} from '../api'
export async function startInterview(s){
 const cloud=await cloudPermission()
 const {data}=await api.post('/start',{cloud,role:s.target_role,mode:s.interview_type,level:s.difficulty,count:s.question_count})
 return {...data,cloud}
}
export async function uploadInterviewAudio({audioBlob,preview=false}){
 const body=new FormData();body.append('audio',audioBlob,'answer.webm')
 return (await api.post('/interview/upload-audio',body,{params:{preview},timeout:preview?18000:100000})).data
}
