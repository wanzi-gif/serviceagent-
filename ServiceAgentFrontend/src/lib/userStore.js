// 本地演示账号：仅保存在当前浏览器 localStorage，不连接后端、不用于真实鉴权。
const ACCOUNTS_KEY = 'serviceagent_accounts'
const SESSION_KEY = 'serviceagent_session'

function readJson(key, fallback) {
  try {
    const raw = localStorage.getItem(key)
    return raw ? JSON.parse(raw) : fallback
  } catch {
    return fallback
  }
}

function writeJson(key, value) {
  try {
    localStorage.setItem(key, JSON.stringify(value))
  } catch {
    // 隐私模式等场景下写入失败时静默忽略
  }
}

export function getCurrentUser() {
  const session = readJson(SESSION_KEY, null)
  return session && session.username ? session : null
}

export function registerAccount(username, password) {
  const name = String(username || '').trim()
  if (name.length < 2 || name.length > 20) {
    return { ok: false, error: '用户名长度需为 2–20 个字符' }
  }
  if (String(password || '').length < 6) {
    return { ok: false, error: '密码至少需要 6 位' }
  }
  const accounts = readJson(ACCOUNTS_KEY, [])
  if (accounts.some(item => item.username.toLowerCase() === name.toLowerCase())) {
    return { ok: false, error: '该用户名已被注册，请直接登录' }
  }
  accounts.push({ username: name, password: String(password), createdAt: new Date().toISOString() })
  writeJson(ACCOUNTS_KEY, accounts)
  return loginAccount(name, password)
}

export function loginAccount(username, password) {
  const name = String(username || '').trim()
  if (!name || !password) {
    return { ok: false, error: '请输入用户名和密码' }
  }
  const accounts = readJson(ACCOUNTS_KEY, [])
  const account = accounts.find(item => item.username.toLowerCase() === name.toLowerCase())
  if (!account) {
    return { ok: false, error: '账号不存在，请先注册' }
  }
  if (account.password !== String(password)) {
    return { ok: false, error: '密码不正确' }
  }
  const session = {
    username: account.username,
    loginAt: new Date().toISOString()
  }
  writeJson(SESSION_KEY, session)
  return { ok: true, user: session }
}

export function logoutAccount() {
  try {
    localStorage.removeItem(SESSION_KEY)
  } catch {
    // 忽略
  }
}
