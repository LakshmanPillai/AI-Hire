import {createContext,useContext,useEffect,useState} from 'react';
import api from '../services/api';
const AuthContext=createContext();
export function AuthProvider({children}){
 const [user,setUser]=useState(null),[loading,setLoading]=useState(true);
 useEffect(()=>{
  api.get('/me').then(r=>setUser(r.data)).catch(()=>setUser(null)).finally(()=>setLoading(false))
 },[]);
 async function logout(){await api.post('/logout',{});sessionStorage.clear();location.replace('/login')}
 return <AuthContext.Provider value={{user,loading,login:setUser,logout}}>{children}</AuthContext.Provider>
}
export function useAuth(){return useContext(AuthContext)}
