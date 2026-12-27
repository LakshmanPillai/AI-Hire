import api from '../api'
export async function deleteAccount(email,password){await api.delete('/me',{data:{email,password}})}
