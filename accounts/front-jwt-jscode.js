function getCookie(name) {
  return document.cookie.split("; ").find(r => r.startsWith(name + "="))?.split("=")[1];
}

const api = axios.create({ baseURL: "/api", withCredentials: true });

api.interceptors.request.use((config) => {
  const csrf = getCookie("csrftoken");
  if (csrf) config.headers["X-CSRFToken"] = csrf;   // needed for POST/PUT/PATCH/DELETE
  return config;
});

api.interceptors.response.use(
  (res) => res,
  async (error) => {
    const original = error.config;
    if (error.response?.status === 401 && !original._retry && !original.url.includes("/auth/")) {
      original._retry = true;
      await api.post("/auth/refresh/");   // new cookies are set automatically
      return api(original);               // retry the original request
    }
    return Promise.reject(error);
  }
);

// Login
api.post("/auth/login/", { email, password });