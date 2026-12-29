<template>
  <div v-if="open" class="auth-overlay" role="dialog" aria-modal="true" aria-label="用户登录与注册" @click.self="emit('close')">
    <div class="auth-dialog">
      <div class="auth-header">
        <div>
          <span class="auth-kicker">ServiceAgent</span>
          <h2>{{ currentUser ? '账号信息' : (mode === 'login' ? '登录账号' : '创建账号') }}</h2>
        </div>
        <button class="auth-close" type="button" aria-label="关闭" @click="emit('close')">×</button>
      </div>

      <template v-if="currentUser">
        <div class="auth-account">
          <div class="auth-avatar">{{ currentUser.username.slice(0, 1).toUpperCase() }}</div>
          <div>
            <strong>{{ currentUser.username }}</strong>
            <p>已登录 · 本地演示账号</p>
          </div>
        </div>
        <div class="auth-actions">
          <button type="button" class="quiet-button" @click="emit('close')">继续使用</button>
          <button type="button" @click="handleLogout">退出登录</button>
        </div>
      </template>

      <template v-else>
        <div class="auth-tabs" role="tablist">
          <button
            type="button"
            role="tab"
            :aria-selected="mode === 'login'"
            :class="{ active: mode === 'login' }"
            @click="switchMode('login')"
          >登录</button>
          <button
            type="button"
            role="tab"
            :aria-selected="mode === 'register'"
            :class="{ active: mode === 'register' }"
            @click="switchMode('register')"
          >注册</button>
        </div>

        <form class="auth-form" @submit.prevent="submit">
          <label>
            <span>用户名</span>
            <input v-model.trim="username" name="username" autocomplete="username" placeholder="请输入用户名（2–20 个字符）" />
          </label>
          <label>
            <span>密码</span>
            <input v-model="password" name="password" type="password" :autocomplete="mode === 'login' ? 'current-password' : 'new-password'" placeholder="请输入密码（至少 6 位）" />
          </label>
          <label v-if="mode === 'register'">
            <span>确认密码</span>
            <input v-model="confirmPassword" name="confirmPassword" type="password" autocomplete="new-password" placeholder="请再次输入密码" />
          </label>

          <p v-if="error" class="auth-error" role="alert">{{ error }}</p>

          <button class="auth-submit" type="submit">{{ mode === 'login' ? '登录' : '创建账号并登录' }}</button>
        </form>

        <p class="auth-hint">本地演示账号，仅保存在当前浏览器，不会上传到服务器。</p>
      </template>
    </div>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import { loginAccount, logoutAccount, registerAccount } from './lib/userStore'

const props = defineProps({
  open: { type: Boolean, default: false },
  currentUser: { type: Object, default: null }
})

const emit = defineEmits(['close', 'login', 'logout'])

const mode = ref('login')
const username = ref('')
const password = ref('')
const confirmPassword = ref('')
const error = ref('')

watch(() => props.open, visible => {
  if (visible) {
    error.value = ''
    password.value = ''
    confirmPassword.value = ''
  }
})

function switchMode(next) {
  mode.value = next
  error.value = ''
}

function submit() {
  error.value = ''
  if (mode.value === 'register' && password.value !== confirmPassword.value) {
    error.value = '两次输入的密码不一致'
    return
  }
  const result = mode.value === 'login'
    ? loginAccount(username.value, password.value)
    : registerAccount(username.value, password.value)
  if (!result.ok) {
    error.value = result.error
    return
  }
  emit('login', result.user)
}

function handleLogout() {
  logoutAccount()
  emit('logout')
}
</script>

<style scoped>
.auth-overlay {
  position: fixed;
  inset: 0;
  z-index: 20;
  display: grid;
  place-items: center;
  padding: 20px;
  background: rgba(27, 32, 51, 0.38);
  backdrop-filter: blur(6px);
}

.auth-dialog {
  width: min(420px, 100%);
  padding: 26px 26px 22px;
  border: 1px solid var(--line);
  border-radius: 20px;
  background: var(--panel);
  box-shadow: 0 28px 70px rgba(27, 32, 51, 0.24);
}

.auth-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 18px;
}

.auth-kicker {
  color: var(--accent);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.auth-header h2 {
  margin: 4px 0 0;
  color: var(--text);
  font-size: 22px;
  font-weight: 750;
}

.auth-close {
  width: 34px;
  min-height: 34px;
  padding: 0;
  border: 1px solid var(--line);
  border-radius: 999px;
  background: var(--panel-2);
  color: var(--text-soft);
  font-size: 20px;
  line-height: 1;
  box-shadow: none;
}

.auth-close:hover:not(:disabled) {
  background: var(--panel-3);
  color: var(--text);
  box-shadow: none;
}

.auth-tabs {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 4px;
  padding: 4px;
  margin-bottom: 18px;
  border: 1px solid var(--line);
  border-radius: 999px;
  background: var(--panel-3);
}

.auth-tabs button {
  min-height: 36px;
  border: 0;
  border-radius: 999px;
  background: transparent;
  color: var(--text-soft);
  box-shadow: none;
  font-size: 14px;
}

.auth-tabs button:hover:not(:disabled) {
  background: rgba(255, 255, 255, 0.7);
  box-shadow: none;
}

.auth-tabs button.active {
  background: var(--panel);
  color: var(--accent-ink);
  box-shadow: var(--shadow-low);
}

.auth-form {
  display: grid;
  gap: 14px;
}

.auth-form label {
  display: grid;
  gap: 6px;
  color: var(--text-soft);
  font-size: 13px;
  font-weight: 600;
}

.auth-error {
  margin: 0;
  padding: 10px 12px;
  border-radius: 10px;
  background: var(--red-soft);
  color: #9c2b2b;
  font-size: 13px;
  line-height: 1.5;
}

.auth-submit {
  width: 100%;
  min-height: 44px;
  margin-top: 2px;
  font-size: 15px;
}

.auth-hint {
  margin: 16px 0 0;
  color: var(--muted);
  font-size: 12px;
  line-height: 1.6;
  text-align: center;
}

.auth-account {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 16px;
  border: 1px solid var(--line);
  border-radius: 14px;
  background: var(--panel-2);
}

.auth-avatar {
  display: grid;
  place-items: center;
  width: 44px;
  height: 44px;
  border-radius: 999px;
  background: var(--accent-soft);
  color: var(--accent-ink);
  font-size: 17px;
  font-weight: 700;
}

.auth-account strong {
  display: block;
  color: var(--text);
  font-size: 16px;
}

.auth-account p {
  margin: 3px 0 0;
  color: var(--muted);
  font-size: 13px;
}

.auth-actions {
  display: flex;
  gap: 10px;
  margin-top: 18px;
}

.auth-actions > button {
  flex: 1;
}
</style>
