import {useAuth} from "../context/AuthContext";
import api from "../services/api";
import { useEffect, useState } from "react";
import DashboardLayout from "../components/dashboard/layout/DashboardLayout";
import { getProfile } from "../services/profile/profileService";
import { deleteAccount } from "../services/profile/accountService";
function Profile() {
  const {login}=useAuth();
  const [profile, setProfile] = useState(null);

  const [saving,setSaving]=useState(false)
  const [message,setMessage]=useState("")
  const [failed,setFailed]=useState(false)
  async function saveProfile(e){
    e.preventDefault()
    const form=new FormData(e.currentTarget)
    setSaving(true);setMessage("")
    try{
      const {data}=await api.patch("/me",Object.fromEntries(form))
      setProfile(data); login(data)
      setMessage("Profile saved.")
    }catch(error){setMessage(error.response?.data?.detail||"Could not save your profile. Try again.")}
    finally{setSaving(false)}
  }
  useEffect(() => {
    async function loadProfile() {
      try {
        const data = await getProfile();
        setProfile(data);
      } catch (err) {
        setFailed(true);
      }
    }

    loadProfile();
  }, []);

  if (!profile) {
    return (
      <DashboardLayout>
        <div className="p-10">
          {failed?<button onClick={()=>location.reload()}>Could not load profile. Retry</button>:"Loading..."}
        </div>
      </DashboardLayout>
    );
  }

  return (
    <DashboardLayout>
      <div className="mx-auto max-w-4xl">

        <h1 className="mb-8 text-4xl font-bold text-slate-900">
          My Profile
        </h1>

        <div className="rounded-3xl border border-slate-200 bg-white p-8 shadow-sm">

          <div className="flex flex-col items-center">

            <div className="flex h-28 w-28 items-center justify-center rounded-full bg-blue-600 text-4xl font-bold text-white">
              {profile.name?.charAt(0).toUpperCase()}
            </div>

            <h2 className="mt-5 text-2xl font-bold">
              {profile.name}
            </h2>

            <p className="text-slate-500">
              AIHire Candidate
            </p>

          </div>

          <form onSubmit={saveProfile}><div className="mt-10 grid gap-6 md:grid-cols-2">

            <div>
              <label className="text-sm font-medium text-slate-500">
                Full Name
              </label>

              <div className="mt-2 rounded-xl border border-slate-200 bg-slate-50 p-4">
                {profile.name}
              </div>
            </div>

            <div>
              <label className="text-sm font-medium text-slate-500">
                Email
              </label>

              <div className="mt-2 rounded-xl border border-slate-200 bg-slate-50 p-4">
                {profile.email}
              </div>
            </div>

            <label className="text-sm font-medium text-slate-600">Phone Number
              <input key={'phone'+profile.phone} type="tel" autoComplete="tel" name="phone" maxLength={30} placeholder="Add phone number" defaultValue={profile.phone||""} className="mt-2 block w-full rounded-xl border border-slate-200 bg-slate-50 p-4 text-base text-slate-900 focus:border-blue-500"/>
            </label>
            <label className="text-sm font-medium text-slate-600">College
              <input key={'college'+profile.college} name="college" maxLength={160} placeholder="Add college" defaultValue={profile.college||""} className="mt-2 block w-full rounded-xl border border-slate-200 bg-slate-50 p-4 text-base text-slate-900 focus:border-blue-500"/>
            </label>
          </div>
          <div className="mt-6 flex flex-wrap items-center gap-4">
            <button disabled={saving} className="rounded-xl bg-blue-600 px-6 py-3 font-semibold text-white hover:bg-blue-700">{saving?"Saving…":"Save Changes"}</button>
            <button type="reset" className="text-slate-600" onClick={()=>setMessage("")}>Reset</button>
            <span role="status" className={message==="Profile saved."?"text-emerald-700":"text-red-700"}>{message}</span>
          </div></form>
          <dialog id="password" className="m-auto rounded-2xl p-7 backdrop:bg-black/40">
          <form className="grid gap-4" onSubmit={async e=>{
            e.preventDefault();const {current,next}=e.currentTarget.elements
            try {await api.post("/password",{data:{email:profile.email,password:current.value},new_password:next.value});location.replace('/login')}
            catch(err){alert(err.response?.data?.detail||'Try again.')}
          }}>
            <h2 className="text-xl font-bold">Change Password</h2>
            <input name="current" required type="password" placeholder="Current password" className="rounded-xl border p-3"/>
            <input name="next" required minLength={8} type="password" placeholder="New password" className="rounded-xl border p-3"/>
            <button className="rounded-xl bg-blue-600 p-3 text-white">Save and sign in</button>
            <button type="button" onClick={()=>document.getElementById("password").close()}>Cancel</button>
          </form></dialog>
          <div className="mt-12 flex flex-wrap gap-4">

            <button
              onClick={()=>{const dialog=document.getElementById("password");dialog.showModal()}}
              className="rounded-xl bg-blue-600 px-6 py-3 font-semibold text-white hover:bg-blue-700"
            >
              Change Password
            </button>

            <button
              onClick={async () => {
                await api.post("/logout",{});
                localStorage.removeItem("aihire_user");
                localStorage.removeItem("aihire_token");
                sessionStorage.clear();

                window.location.replace("/login");
              }}
              className="rounded-xl bg-slate-800 px-6 py-3 font-semibold text-white hover:bg-slate-900"
            >
              Logout
            </button>

            <button
              onClick={async () => {
                const ok = window.confirm(
                  "Delete your AIHire account permanently?"
                );

                if (!ok) return;

                try {
                  const password=prompt("Confirm your password to delete your account.")
                  if(!password)return
                  await deleteAccount(profile.email,password);
                  localStorage.removeItem("aihire_user");
                  localStorage.removeItem("aihire_token");
                  sessionStorage.clear();

                  window.location.replace("/signup");

                } catch (err) {
                  console.error(err);
                  alert("Unable to delete account.");
                }
              }}
              className="rounded-xl bg-red-600 px-6 py-3 font-semibold text-white hover:bg-red-700"
            >
              Delete Account
            </button>

          </div>

        </div>

      </div>
    </DashboardLayout>
  );
}

export default Profile;