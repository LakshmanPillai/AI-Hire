import api from "../api";
export async function signup(data){await api.post('/signup',data);await api.post('/logout',{})}
export async function login(data){
 sessionStorage.clear();
 await api.post('/login',data);
 return {user:(await api.get('/me')).data}
}
