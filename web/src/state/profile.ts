// The owner's profile: set once on the Welcome page, reused by every job. Kept in the browser.
import type { Business } from '../api/types'
import { createStore, useStore } from './store'

export interface Profile extends Business {
  kind?: string // "Cupcake shop", shown in the sidebar card
}

export const profileStore = createStore<Profile | null>(null, 'clarity.profile')

export function useProfile() {
  return useStore(profileStore)
}

export function saveProfile(profile: Profile) {
  profileStore.set(profile)
}

/** The Business the API expects. The backend wants the type in the name: "Ballard Cupcake Co., a cupcake shop". */
export function toBusiness(profile: Profile): Business {
  const kind = profile.kind?.trim()
  return {
    name: kind ? `${profile.name}, a ${kind.toLowerCase()}` : profile.name,
    area: profile.area,
    details: profile.details ?? '',
    stage: profile.stage ?? 'running',
    link: profile.link ?? '',
  }
}
