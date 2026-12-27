import api from '../api'
export async function getDashboardStats(){
 const {data}=await api.get('/history')
 const scores=data.map(d=>d.overallScore).filter(Number.isFinite)
 return {totalInterviews:data.length,recentInterviews:data.slice(0,5),
 averageScore:scores.length?Math.round(scores.reduce((a,b)=>a+b,0)/scores.length):'—',
 highestScore:scores.length?Math.max(...scores):'—',latestScore:data[0]?.overallScore??'—'}
}
