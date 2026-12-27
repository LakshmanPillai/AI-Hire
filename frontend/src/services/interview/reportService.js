import api from '../api'
export async function generateFinalReport(payload){
 const {data}=await api.post('/finish',payload)
 return {...(await api.get('/history/'+data.id)).data,id:data.id}
}
