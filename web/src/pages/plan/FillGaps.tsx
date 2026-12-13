// "Fill the gaps": one box for each [placeholder] in the plan. Updating swaps the owner's words into the plan
// here in the browser. Nothing is sent and nothing is looked up; these are numbers only the owner has.
import { useState } from 'react'
import { TextField } from '../../components/Inputs'
import { placeholders } from '../../lib/format'

export function FillGaps({ plan, onUpdate }: { plan: string; onUpdate: (plan: string) => void }) {
  const names = placeholders(plan)
  const [values, setValues] = useState<Record<string, string>>({})
  const filled = names.filter((n) => values[n]?.trim())

  if (names.length === 0) {
    return (
      <section className="card side-card">
        <h2 className="h2" style={{ fontSize: 19 }}>
          Fill the gaps
        </h2>
        <p className="small" style={{ fontSize: 13, lineHeight: 1.5 }}>
          No gaps left in the plan. Ask a follow-up below if something needs another look.
        </p>
      </section>
    )
  }

  const update = () => {
    let next = plan
    for (const name of filled) {
      next = next.split(`[${name}]`).join(values[name].trim())
    }
    onUpdate(next)
    setValues({})
  }

  return (
    <form
      className="card side-card"
      style={{ gap: 14 }}
      onSubmit={(e) => {
        e.preventDefault()
        update()
      }}
    >
      <h2 className="h2" style={{ fontSize: 19 }}>
        Fill the gaps
      </h2>
      {names.slice(0, 12).map((name) => (
        <TextField
          key={name}
          label={name.charAt(0).toUpperCase() + name.slice(1)}
          value={values[name] ?? ''}
          onChange={(v) => setValues((now) => ({ ...now, [name]: v }))}
          maxLength={200}
        />
      ))}
      <button type="submit" className="btn btn--primary" disabled={filled.length === 0}>
        Update the plan
      </button>
    </form>
  )
}
