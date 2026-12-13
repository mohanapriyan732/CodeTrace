import { useSyncExternalStore } from 'react'

const STORAGE_KEY = 'noevanta-theme'
const listeners = new Set()

function readTheme() {
  if (typeof document === 'undefined') return 'light'
  return document.documentElement.dataset.theme === 'dark' ? 'dark' : 'light'
}

let currentTheme = readTheme()

function subscribe(listener) {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

function getSnapshot() {
  return currentTheme
}

export function setTheme(nextTheme) {
  currentTheme = nextTheme === 'dark' ? 'dark' : 'light'
  if (typeof document !== 'undefined') {
    document.documentElement.dataset.theme = currentTheme
  }
  try {
    window.localStorage.setItem(STORAGE_KEY, currentTheme)
  } catch {
    // Theme still applies for this page view if storage is unavailable.
  }
  listeners.forEach((listener) => listener())
}

export function useTheme() {
  const theme = useSyncExternalStore(subscribe, getSnapshot, () => 'light')
  return [theme, setTheme]
}

export { STORAGE_KEY as THEME_STORAGE_KEY }
