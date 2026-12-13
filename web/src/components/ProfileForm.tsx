// A plain profile form, so jobs can run before the Welcome page is built. The Welcome page (Main.dc.html /
// MainIdea.dc.html) should replace this with the real flow, including "paste a link" (readProfile in the API).
import { useState, type FormEvent } from 'react'
import { saveProfile, useProfile, type Profile } from '../state/profile'
import { TextField } from './Inputs'

export function ProfileForm({ onSaved }: { onSaved?: (profile: Profile) => void }) {
  const current = useProfile()
  const [name, setName] = useState(current?.name ?? '')
  const [kind, setKind] = useState(current?.kind ?? '')
  const [area, setArea] = useState(current?.area ?? '')
  const [details, setDetails] = useState(current?.details ?? '')
  const [stage, setStage] = useState<'running' | 'idea'>(current?.stage ?? 'running')

  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (!name.trim() || !area.trim()) return
    const profile: Profile = { name: name.trim(), kind: kind.trim(), area: area.trim(), details: details.trim(), stage }
    saveProfile(profile)
    onSaved?.(profile)
  }

  return (
    <form onSubmit={submit} className="card card--pad" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <fieldset style={{ border: 'none', padding: 0, margin: 0, display: 'flex', gap: 8, flexWrap: 'wrap' }}>
        <legend className="field__label" style={{ marginBottom: 6 }}>
          Where are you starting from?
        </legend>
        {(['running', 'idea'] as const).map((value) => (
          <label key={value} className="pill" style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
            <input type="radio" name="stage" value={value} checked={stage === value} onChange={() => setStage(value)} />
            {value === 'running' ? 'I run a business' : 'I have an idea'}
          </label>
        ))}
      </fieldset>
      <TextField
        label={stage === 'idea' ? 'Your idea, in a few words' : 'Business name'}
        value={name}
        onChange={setName}
        required
        mic
      />
      <TextField label="What kind of business" hint="For example: cupcake shop" value={kind} onChange={setKind} />
      <TextField label="Neighborhood and city" hint="For example: Ballard, Seattle" value={area} onChange={setArea} required mic />
      <TextField
        label="More in your own words (optional)"
        hint="What you sell, your prices, what you want right now"
        value={details}
        onChange={setDetails}
        multiline
        mic
      />
      <button type="submit" className="btn btn--primary btn--lg" disabled={!name.trim() || !area.trim()}>
        Save profile
      </button>
    </form>
  )
}
