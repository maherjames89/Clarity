// Business plans written from an idea test, kept in the browser by the idea test's saved-result id.
import { createStore, useStore } from './store'

export interface SavedPlan {
  plan: string // markdown, with [placeholders] the owner has not filled yet
  createdAt: string // ISO time
}

export const plansStore = createStore<Record<string, SavedPlan>>({}, 'clarity.plans')

export function usePlans() {
  return useStore(plansStore)
}

export function savePlan(resultId: string, plan: string, createdAt = new Date().toISOString()) {
  plansStore.set((all) => ({ ...all, [resultId]: { plan, createdAt } }))
}
