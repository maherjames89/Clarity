// A job on Home: icon tile, job name, the owner's question in quotes. The recommended job is the dark card.
import type { ReactNode } from 'react'
import { Link } from 'react-router'

export function JobCard({
  to,
  icon,
  title,
  question,
  recommended = false,
}: {
  to: string
  icon: ReactNode
  title: string
  question: string // without quotes, e.g. Where can I sell next, and how do I get a spot?
  recommended?: boolean
}) {
  return (
    <Link to={to} className={recommended ? 'job-card job-card--dark' : 'job-card'}>
      <span className="job-card__icon">{icon}</span>
      <span className="job-card__text">
        <span className="job-card__title">{title}</span>
        <span className="job-card__question">"{question}"</span>
      </span>
    </Link>
  )
}
