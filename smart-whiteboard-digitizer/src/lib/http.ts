const TOKEN_KEY = "boardvision_token";
const USER_KEY = "boardvision_user";

/** fetch kèm JWT. Token hết hạn/không hợp lệ thì đăng xuất và về trang đăng nhập. */
export async function authFetch(input: string, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers);
  const token = localStorage.getItem(TOKEN_KEY);
  if (token) headers.set("Authorization", `Bearer ${token}`);

  const response = await fetch(input, { ...init, headers });
  if (response.status === 401 && token) {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
    window.location.assign("/login");
  }
  return response;
}
