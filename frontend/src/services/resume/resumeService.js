import api,{cloudPermission} from '../api'
export async function uploadResume(file){
 const body=new FormData();body.append("file",file)
 return (await api.post('/resume',body)).data
}
async function scan(role,job){
 const cloud=await cloudPermission()
 const {data}=await api.post('/scan',{role,job,cloud})
 const r=job?data.match:data
 const advice=data.advice||{
 overview:"Local analysis · "+r.matched_skills.length+" matching skills. This estimate uses the resume text and section structure.",
 strengths:r.matched_skills.map(s=>"Your resume includes "+s+"."),
 priority_improvements:{high:r.tips.slice(0,1),medium:r.tips.slice(1),low:[]},
 next_steps:r.tips, interview_readiness:"Practise explaining your matched skills with project examples.",
 motivation:"Focus on one improvement at a time."}
 return {...r,...advice}
}
export const analyzeATS=role=>scan(role,'')
export const analyzeMatch=(job,role)=>scan(role,job)
