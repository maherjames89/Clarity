// A tiny store pattern: module-level state + useSyncExternalStore. No accounts, so what must survive a reload
// (the profile and saved results) lives in localStorage.
import { useSyncExternalStore } from 'react'

export interface Store<T> {
  get(): T
  set(value: T | ((old: T) => T)): void
  subscribe(listener: () => void): () => void
}

export function createStore<T>(initial: T, storageKey?: string): Store<T> {
  let value = initial
  if (storageKey) {
    try {
      const raw = localStorage.getItem(storageKey)
      if (raw) value = JSON.parse(raw) as T
    } catch {
      // unreadable or blocked storage: start fresh
    }
  }
  const listeners = new Set<() => void>()
  return {
    get: () => value,
    set(next) {
      value = typeof next === 'function' ? (next as (old: T) => T)(value) : next
      if (storageKey) {
        try {
          localStorage.setItem(storageKey, JSON.stringify(value))
        } catch {
          // full or blocked storage: keep it in memory for this visit
        }
      }
      listeners.forEach((listener) => listener())
    },
    subscribe(listener) {
      listeners.add(listener)
      return () => listeners.delete(listener)
    },
  }
}

export function useStore<T>(store: Store<T>): T {
  return useSyncExternalStore(store.subscribe, store.get, store.get)
}
