import api from "../api";

export async function getProfile() {
  const response = await api.get("/me");
  return response.data;
}