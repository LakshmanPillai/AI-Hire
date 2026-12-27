import api,{cloudPermission} from '../api'
export async function tailorResume(job,role){
 const {data}=await api.post('/scan',{role,job,tailor:true,cloud:await cloudPermission()})
 const d=data.draft
 return {tailored_resume:{...d,professional_summary:d.summary}}
}
