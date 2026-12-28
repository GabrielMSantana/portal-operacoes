/** Único ponto que conhece as chaves de sessão gravadas no navegador. */
const TOKEN_KEY = "token";
const USER_KEY = "auth_user";
const REDIRECT_MESSAGE_KEY = "auth_redirect_message";

export const session = {
  getToken: () => localStorage.getItem(TOKEN_KEY),
  hasStoredSession: () => Boolean(localStorage.getItem(TOKEN_KEY) && localStorage.getItem(USER_KEY)),
  save(token: string, user: unknown) {
    localStorage.setItem(TOKEN_KEY, token);
    this.saveUser(user);
  },
  saveUser: (user: unknown) => localStorage.setItem(USER_KEY, JSON.stringify(user)),
  clear() {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
  },
  setRedirectMessage: (message: string) => sessionStorage.setItem(REDIRECT_MESSAGE_KEY, message),
  getRedirectMessage: () => sessionStorage.getItem(REDIRECT_MESSAGE_KEY) ?? "",
  clearRedirectMessage: () => sessionStorage.removeItem(REDIRECT_MESSAGE_KEY),
};
