import axios from "axios";
const api=axios.create({baseURL:"/api",headers:{"X-AIHire":"1"}});
api.interceptors.response.use(r=>r,e=>{
 if(e.response?.status===401 && !["/","/login","/signup"].includes(location.pathname)) location.replace("/login");
 return Promise.reject(e);
});
export async function cloudPermission(){
 const {providers}=(await api.get("/me")).data;
 if(!providers.length)return false;
 if(sessionStorage.getItem('cloudOK')===providers.join(','))return true;
 const ok=window.confirm("Allow "+providers.join(" → ")+" to process resume and job text, interview questions transcripts and submitted code for this tab? Providers switch automatically if unavailable. Cancel to use local practice.");
 if(ok) sessionStorage.setItem("cloudOK",providers.join(","));
 return ok;
}
export default api;
